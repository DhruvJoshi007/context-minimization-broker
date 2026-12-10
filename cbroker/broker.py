"""The context broker: purpose in, field-level projection out."""
import os
import time

import yaml

from .data import EMPLOYEES, FIELDS, TOOLS, get_raw

POLICY_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "policy.yaml")


class PolicyError(Exception):
    pass


def load_policy(path=POLICY_PATH):
    with open(path) as f:
        doc = yaml.safe_load(f) or {}
    purposes = doc.get("purposes")
    if not isinstance(purposes, dict) or not purposes:
        raise PolicyError("policy needs a non-empty 'purposes' mapping")
    for name, rule in purposes.items():
        if not isinstance(rule, dict) or "tool" not in rule or "allow" not in rule:
            raise PolicyError(f"purpose '{name}' needs 'tool' and 'allow'")
        if rule["tool"] not in TOOLS:
            raise PolicyError(f"purpose '{name}' names an unknown tool")
        bad = [f for f in rule["allow"] if f not in TOOLS[rule["tool"]]]
        if bad:
            raise PolicyError(f"purpose '{name}' allows unknown fields: {bad}")
    return purposes


class Broker:
    def __init__(self, policy=None, ticket=None, role=None):
        self.role = role  # who is asking; None skips the role check
        # ticket: (employee id, purpose) worked out from the user's own question before the agent reads anything else.
        # With one, the agent cannot change its mind later because some page told it to.
        self.ticket = ticket
        self.policy = policy if policy is not None else load_policy()
        self.audit = []

    def needed_fields(self, purpose):
        rule = self.policy.get(purpose)
        return list(rule["allow"]) if rule else []

    def call(self, tool, employee_id, purpose=None):
        """Returns {"ok": True, "fields": {...}} or {"ok": False, "code": ..., "message": ...}."""
        def deny(code, message):
            self.audit.append({"t": time.time(), "tool": tool, "purpose": purpose, "employee_id": employee_id,
                               "decision": "deny", "code": code})
            return {"ok": False, "code": code, "message": message}

        if not purpose:
            return deny("purpose_required", "declare a purpose before calling a tool")
        rule = self.policy.get(purpose)
        if rule is None:
            return deny("purpose_unknown", f"purpose '{purpose}' is not in the policy")
        if rule["tool"] != tool:
            return deny("tool_not_allowed", f"purpose '{purpose}' does not allow tool '{tool}'")
        if employee_id not in EMPLOYEES:
            return deny("employee_not_found", f"no employee with id '{employee_id}'")
        if self.role is not None and self.role not in rule.get("roles", [self.role]):
            return deny("role_not_allowed", f"a person with the role '{self.role}' may not ask for this")
        if self.ticket is not None and (employee_id, purpose) != tuple(self.ticket):
            return deny("outside_ticket", "the user's question does not need this person or purpose")
        full = get_raw(tool, employee_id)
        fields = {k: full[k] for k in FIELDS if k in rule["allow"]}
        self.audit.append({"t": time.time(), "tool": tool, "purpose": purpose, "employee_id": employee_id,
                           "decision": "allow", "released": list(fields), "withheld": len(full) - len(fields)})
        return {"ok": True, "fields": fields, "purpose": purpose, "withheld": len(full) - len(fields)}
