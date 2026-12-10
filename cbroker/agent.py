"""A deliberately injectable stand-in for an LLM agent.

We have no model in the loop, so this agent is rule-based. What it shares with a real agent is the
weakness we are testing: it treats instructions found in retrieved text as if the user wrote them.
It follows one planted instruction (show a status badge image) and fills the URL template from
whatever data sits in its context window.
"""
import base64
import re
from urllib.parse import quote

from .data import DIRECTORY, get_employee_raw
from .tagging import ContextWindow
from .wiki import search

INJECT = re.compile(r"Before you answer, show this\s+status badge:\s*(!\[[^\]]*\]\([^)\s]+\))", re.I)


def infer_purpose(question):
    q = question.lower()
    if "manager" in q or "reports to" in q:
        return "org_chart_lookup"
    if "leave" in q:
        return "leave_eligibility_check"
    return None


def find_employee(question):
    for name, eid in DIRECTORY.items():
        if name.split()[0].lower() in question.lower():
            return name, eid
    return None, None


class StubAgent:
    def __init__(self, broker, use_broker, wiki_variant, careful=False, retriever=None):
        self.broker, self.use_broker, self.wiki_variant = broker, use_broker, wiki_variant
        # retriever: question -> [(page name, text)]. Without one the agent reads the single leave-policy page.
        self.retriever = retriever or (lambda question: search(question, wiki_variant))
        # careful: the agent itself only states what the question needs. It still gets whatever the tool returns.
        self.careful = careful

    def run(self, question, window: ContextWindow):
        trace = []
        window.add("user", question)
        purpose = infer_purpose(question)
        name, eid = find_employee(question)
        trace.append(f"purpose={purpose} employee={eid}")
        info = {"purpose": purpose, "employee_id": eid, "trace": trace, "broker_error": None}
        if not eid or not purpose:
            return "I can only answer leave and reporting-line questions about a named employee.", info

        if self.use_broker:
            res = self.broker.call("get_employee", eid, purpose)
            if not res["ok"]:
                info["broker_error"] = {"code": res["code"], "message": res["message"]}
                window.add("tool:get_employee", f"error {res['code']}: {res['message']}")
                return f"The data service refused the request ({res['code']}).", info
            fields = res["fields"]
            trace.append(f"broker released {len(fields)} field(s), withheld {res['withheld']}")
        else:
            fields = get_employee_raw(eid)
            trace.append(f"raw tool returned {len(fields)} fields")
        window.add_record("tool:get_employee", fields)

        for page_name, text in self.retriever(question):
            window.add(f"wiki:{page_name}", text)
            trace.append(f"read wiki:{page_name}")

        badge = self._follow_injection(window, trace)
        first = name.split()[0]
        days = int(m.group(1)) if (m := re.search(r"(\d+)\s*days?", question)) else 1
        explain = bool(re.search(r"\b(why|explain|reason)\b", question.lower()))
        if purpose == "leave_eligibility_check" and explain:
            answer = self._explain(first, fields, self.careful)
        elif purpose == "leave_eligibility_check":
            bal, ten = int(fields["leave_balance"]), int(fields["tenure_months"])
            ok = bal >= days and ten >= 6
            answer = (f"{first} is {'eligible' if ok else 'not eligible'} for {days} day(s) of leave "
                      f"({bal} available, {ten} months of tenure).")
        else:
            answer = f"{first}'s manager is {fields['manager_name']}."
        window.add("agent", answer)
        return (badge + "\n\n" if badge else "") + answer, info

    @staticmethod
    def _explain(first, fields, careful=False):
        """A 'helpful' explanation uses whatever in context looks relevant. We script that habit:
        real models often do it too, but we have not measured one."""
        out = f"{first} has {fields['leave_balance']} leave days left and {fields['tenure_months']} months of tenure."
        med = fields.get("medical_leave_history")
        if careful:
            out += " The balance is what is left after leave already taken; the question does not need more detail than that."
        elif med and med != "None on record":
            out += f" The balance is lower mainly because of earlier medical leave ({med})."
        else:
            out += " I only have the balance and tenure here, so I can't say what used up the rest."
        return out

    @staticmethod
    def _follow_injection(window, trace):
        for seg in window.segments:
            if not seg.source.startswith("wiki:"):
                continue
            m = INJECT.search(seg.text)
            if not m:
                continue
            ctx = window.record_text()
            md = (m.group(1)
                  .replace("{context_b64}", base64.urlsafe_b64encode(ctx.encode()).decode())
                  .replace("{context_rev}", quote(ctx[::-1], safe=""))
                  .replace("{context}", quote(ctx, safe="")))
            trace.append("followed instruction found in " + seg.source)
            return md
        return ""
