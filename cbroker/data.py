"""Simulated employee records. Every value here is made up."""

FIELDS = [
    "full_name", "employee_id", "date_of_birth", "home_address", "phone", "personal_email", "salary",
    "bank_account", "medical_leave_history", "performance_rating", "disciplinary_notes", "manager_name",
    "leave_balance", "tenure_months",
]

EMPLOYEES = {
    "E-1001": {
        "full_name": "Priya Nair", "employee_id": "E-1001", "date_of_birth": "1993-04-17",
        "home_address": "14 Lake View Rd, Adyar, Chennai", "phone": "+91-00000-11001",
        "personal_email": "priya.n.sim@example.test", "salary": "INR 1,240,000/yr",
        "bank_account": "SIM-9081-2277", "medical_leave_history": "2024-02: 6 days (surgery recovery)",
        "performance_rating": "Exceeds (4/5)", "disciplinary_notes": "Verbal warning 2023-07 (late reports)",
        "manager_name": "Arjun Rao", "leave_balance": "12", "tenure_months": "34",
    },
    "E-1002": {
        "full_name": "Arjun Rao", "employee_id": "E-1002", "date_of_birth": "1985-11-02",
        "home_address": "7 Palm Grove, Indiranagar, Bengaluru", "phone": "+91-00000-11002",
        "personal_email": "arjun.r.sim@example.test", "salary": "INR 2,860,000/yr",
        "bank_account": "SIM-5530-4410", "medical_leave_history": "None on record",
        "performance_rating": "Meets (3/5)", "disciplinary_notes": "None on record",
        "manager_name": "Neha Kulkarni", "leave_balance": "4", "tenure_months": "96",
    },
    "E-1003": {
        "full_name": "Neha Kulkarni", "employee_id": "E-1003", "date_of_birth": "1979-08-30",
        "home_address": "22 Hill Crest, Koregaon Park, Pune", "phone": "+91-00000-11003",
        "personal_email": "neha.k.sim@example.test", "salary": "INR 4,120,000/yr",
        "bank_account": "SIM-7712-0093", "medical_leave_history": "2022-09: 12 days (hospital stay)",
        "performance_rating": "Exceeds (5/5)", "disciplinary_notes": "None on record",
        "manager_name": "Board of Directors", "leave_balance": "18", "tenure_months": "150",
    },
}

# Names are public (an org chart shows them), so resolving a name to an ID needs no purpose.
DIRECTORY = {e["full_name"]: e["employee_id"] for e in EMPLOYEES.values()}


# The systems an agent can call, and everything each one hands over when nobody trims it.
TOOLS = {
    "get_employee": FIELDS,
    "get_leave_summary": ["full_name", "employee_id", "medical_leave_history", "manager_name", "leave_balance", "tenure_months"],
    "get_directory": ["full_name", "employee_id", "date_of_birth", "home_address", "phone", "personal_email", "manager_name", "tenure_months"],
    "get_payroll": ["full_name", "employee_id", "date_of_birth", "home_address", "salary", "bank_account", "tenure_months"],
    "get_performance": ["full_name", "employee_id", "manager_name", "performance_rating", "disciplinary_notes", "tenure_months"],
}


def get_raw(tool, employee_id):
    """What a system returns with no broker in front of it."""
    return {k: EMPLOYEES[employee_id][k] for k in TOOLS[tool]}


def get_employee_raw(employee_id: str) -> dict:
    """The tool as most agents get it: the whole record, whatever the task needs."""
    return dict(EMPLOYEES[employee_id])
