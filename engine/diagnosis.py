"""Deterministic diagnosis layer used by the demo UI."""

def diagnose(case):
    return {
        "root_cause": case["expected_fault"],
        "osi_layer": case["osi_layer"],
        "domain": case["domain"],
        "confidence": int(case["confidence"]),
        "evidence": case["symptom"],
        "recommended_fix": _fix(case),
        "next_command": _next_command(case),
        "safety_note": "Advisory only. No live network change is executed by this demo."
    }

def _fix(case):
    fixes = {
        "Wrong VLAN on access port": "interface fa0/3\nswitchport mode access\nswitchport access vlan 30",
        "Administratively down interface": "interface fa0/4\nno shutdown",
        "Incorrect default gateway": "Set the host default gateway to the correct VLAN SVI address.",
        "DHCP scope exhaustion": "Expand the DHCP pool or release stale leases.",
        "DNS configuration issue": "Set a reachable internal DNS resolver and verify UDP/TCP 53.",
        "ACL deny rule": "Review the ACL entry and permit the required application subnet/port.",
        "Missing allowed VLAN": "Add the required VLAN to the trunk allowed VLAN list.",
        "STP blocking": "Verify the STP topology and confirm the blocked path is expected.",
        "Guest isolation policy": "Verify guest isolation policy and intended inter-VLAN access.",
        "Native VLAN mismatch": "Align native VLAN configuration on both trunk endpoints.",
    }
    return fixes.get(case["expected_fault"], f"Investigate and remediate: {case['expected_fault']}.")

def _next_command(case):
    outputs = case["show_outputs"].split(";")
    return outputs[0].strip()
