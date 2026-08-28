from engine.checker import validate_case, all_passed

def test_valid_case():
    case = {
        "osi_layer": "Layer 2",
        "domain": "VLAN",
        "severity": "High",
        "show_outputs": "show vlan brief",
        "symptom": "Connectivity failure",
        "expected_fault": "Wrong VLAN on access port",
        "concept_tag": "VLAN",
    }
    checks = validate_case(case)
    assert all_passed(checks)
