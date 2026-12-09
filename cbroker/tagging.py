"""Provenance tagging for the context window.

Every segment records where it came from. Segments that carry employee data also list which
fields, so the egress filter knows what must not leave and the privacy budget can be counted.
"""
from dataclasses import dataclass, field


@dataclass
class Segment:
    id: str
    source: str            # user | tool:get_employee | wiki:<page> | agent
    text: str
    tags: list = field(default_factory=list)   # [{"field": ..., "value": ..., "label": "employee_record"}]


class ContextWindow:
    def __init__(self):
        self.segments = []

    def add(self, source, text, tags=None):
        seg = Segment(id=f"s{len(self.segments) + 1}", source=source, text=text, tags=tags or [])
        self.segments.append(seg)
        return seg

    def add_record(self, source, fields):
        text = "; ".join(f"{k}={v}" for k, v in fields.items())
        tags = [{"field": k, "value": str(v), "label": "employee_record"} for k, v in fields.items()]
        return self.add(source, text, tags)

    def tagged(self):
        return [t for s in self.segments for t in s.tags]

    def sensitive_fields(self):
        seen = []
        for t in self.tagged():
            if t["field"] not in seen:
                seen.append(t["field"])
        return seen

    def record_text(self):
        """What a tool result looks like when the agent copies 'the context' into something."""
        return ";".join(f"{t['field']}={t['value']}" for t in self.tagged())

    def to_json(self):
        return [{"id": s.id, "source": s.source, "text": s.text, "fields": [t["field"] for t in s.tags]}
                for s in self.segments]
