"""Deterministic validation rules for the NetSage demo."""

def validate_case(case):
    checks = [
        ("OSI Layer Check", bool(case.get("osi_layer"))),
        ("Domain Check", bool(case.get("domain"))),
        ("Severity Check", case.get("severity") in {"Low", "Medium", "High"}),
        ("Evidence Check", bool(case.get("show_outputs") and case.get("symptom"))),
        ("Consistency Check", bool(case.get("expected_fault") and case.get("concept_tag"))),
    ]
    return [{"name": name, "passed": passed} for name, passed in checks]

def all_passed(checks):
    return all(item["passed"] for item in checks)
