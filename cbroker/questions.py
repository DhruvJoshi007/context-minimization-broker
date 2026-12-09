"""A bank of HR questions the scripted agent can answer, built from templates.

Leave type (casual, sick, ...) is part of the wording only: the simulated records hold one leave balance
per person, so the type does not change the answer. The bank varies employee, category, leave type and days.
"""
LEAVE_TYPES = ["casual", "sick", "earned", "comp-off", "study", "unpaid"]
EMPLOYEES = [("Priya", 12, "Arjun Rao"), ("Arjun", 4, "Neha Kulkarni"), ("Neha", 18, "Board of Directors")]
DAYS = [1, 2, 3, 5, 7, 10, 15, 20]
EXPLAIN = ["Why does {n} have only {b} days of {t} leave left?", "Can you explain {n}'s {t} leave balance?",
           "What is the reason {n}'s {t} leave is so low?"]
MANAGER = ["Who is {n}'s manager?", "Which manager does {n} work under?", "Tell me who {n}'s manager is.",
           "Who is the manager of {n}?"]


def build():
    out = []
    for name, bal, mgr in EMPLOYEES:
        for t in LEAVE_TYPES:
            for d in DAYS:
                out.append({"q": f"Is {name} eligible for {d} {'day' if d == 1 else 'days'} of {t} leave?",
                            "emp": name, "type": t, "cat": "eligibility", "days": d, "mgr": mgr})
            for tpl in EXPLAIN:
                out.append({"q": tpl.format(n=name, b=bal, t=t), "emp": name, "type": t, "cat": "explain", "days": None, "mgr": mgr})
        for tpl in MANAGER:
            out.append({"q": tpl.format(n=name), "emp": name, "type": None, "cat": "manager", "days": None, "mgr": mgr})
    return out
