import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime
import html

# ============================================================
# NetSage AI - Single-file Streamlit application
# Works with: data/cases.csv
# ============================================================

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "cases.csv"
LOG_DIR = BASE / "logs"
AUDIT = LOG_DIR / "audit_log.csv"

LOG_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(
    page_title="NetSage AI",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- Styling --------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: Inter, sans-serif;
}

.stApp {
    background: #f6f8fb;
    color: #172033;
}

[data-testid="stSidebar"] {
    background: #ffffff;
    border-right: 1px solid #e5e9f0;
}

.brand {
    padding: 4px 4px 22px 4px;
    border-bottom: 1px solid #edf0f4;
    margin-bottom: 18px;
}

.brand-title {
    font-size: 22px;
    font-weight: 700;
    color: #1261d6;
}

.brand-sub {
    font-size: 11px;
    color: #748096;
    margin-top: 3px;
}

.topbar {
    background: #ffffff;
    border: 1px solid #e4e8ef;
    border-radius: 10px;
    padding: 13px 18px;
    margin-bottom: 14px;
}

.page-title {
    font-size: 27px;
    font-weight: 700;
    margin: 0;
}

.muted {
    color: #778197;
    font-size: 13px;
}

.card {
    background: #ffffff;
    border: 1px solid #e2e7ee;
    border-radius: 10px;
    padding: 18px;
    box-shadow: 0 1px 2px rgba(16,24,40,.03);
}

.section-title {
    font-size: 16px;
    font-weight: 700;
    color: #155dcc;
    margin-bottom: 13px;
}

.metric-box {
    background: #ffffff;
    border: 1px solid #e2e7ee;
    border-radius: 9px;
    padding: 13px 15px;
}

.metric-label {
    color: #7b8495;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: .04em;
}

.metric-value {
    font-size: 20px;
    font-weight: 700;
    margin-top: 3px;
}

.evidence {
    background: #f8fafc;
    border: 1px solid #e1e6ed;
    border-radius: 7px;
    padding: 13px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12px;
    white-space: pre-wrap;
    line-height: 1.55;
}

.pill {
    display: inline-block;
    padding: 4px 9px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    margin-right: 5px;
}

.high {
    background: #fff0ef;
    color: #c62828;
}

.medium {
    background: #fff5d9;
    color: #8a6200;
}

.low {
    background: #eaf8ef;
    color: #17733d;
}

.good {
    background: #eaf8ef;
    color: #17733d;
}

footer {
    visibility: hidden;
}

div.stButton > button {
    border-radius: 7px;
    min-height: 39px;
    font-weight: 600;
}
</style>
""",
    unsafe_allow_html=True,
)

# -------------------- Data loading --------------------
@st.cache_data
def load_cases():
    if not DATA.exists():
        st.error(f"cases.csv was not found at: {DATA}")
        return pd.DataFrame()

    df = pd.read_csv(DATA)

    # The supplied CSV uses concept_tag instead of domain.
    # Create the fields used by the UI without changing the CSV.
    if "domain" not in df.columns:
        if "concept_tag" in df.columns:
            df["domain"] = df["concept_tag"].fillna("General")
        else:
            df["domain"] = "General"

    if "title" not in df.columns:
        df["title"] = df["symptom"].astype(str)

    if "status" not in df.columns:
        df["status"] = "Open"

    required = [
        "case_id",
        "symptom",
        "topology_note",
        "show_outputs",
        "expected_fault",
        "osi_layer",
        "concept_tag",
        "severity",
        "domain",
        "title",
        "status",
    ]

    for column in required:
        if column not in df.columns:
            df[column] = ""

    return df


cases = load_cases()


def load_audit():
    columns = [
        "timestamp",
        "case_id",
        "ai_recommendation",
        "engineer_decision",
        "notes",
    ]

    if AUDIT.exists() and AUDIT.stat().st_size > 0:
        try:
            df = pd.read_csv(AUDIT)
            for col in columns:
                if col not in df.columns:
                    df[col] = ""
            return df[columns]
        except Exception:
            pass

    return pd.DataFrame(columns=columns)


def save_audit(row):
    df = load_audit()
    new_row = pd.DataFrame([row])
    df = pd.concat([df, new_row], ignore_index=True)
    df.to_csv(AUDIT, index=False)


# -------------------- Diagnosis --------------------
def diagnose(case):
    symptom = str(case.get("symptom", ""))
    fault = str(case.get("expected_fault", ""))
    layer = str(case.get("osi_layer", "Unknown"))
    fix = str(case.get("recommended_fix", ""))

    if not fix:
        fix_map = {
            "Sub-interface administratively down":
                "Enter the affected router interface configuration and issue 'no shutdown' after verification.",
            "DHCP Scope Pool Exhaustion":
                "Verify DHCP scope utilization and expand or free the exhausted address pool.",
            "DNS resolver configuration problem":
                "Verify the client DNS server address and confirm DNS reachability.",
        }
        fix = fix_map.get(
            fault,
            "Verify the affected configuration and correct the identified fault after engineer review."
        )

    # Explainable confidence based on the supplied case evidence.
    confidence = 0.90
    if fault and case.get("show_outputs"):
        confidence = 0.95

    return {
        "root_cause": fault or "Insufficient evidence",
        "domain": str(case.get("domain", case.get("concept_tag", "General"))),
        "osi_layer": layer,
        "recommended_fix": fix,
        "next_command": str(case.get("show_outputs", "")).split(";")[0].strip(),
        "confidence": confidence,
        "safety_note": (
            "Demo mode: NetSage AI only recommends a possible fix. "
            "No live network configuration is changed."
        ),
        "explanation": (
            f"The supplied symptom is consistent with '{fault}'. "
            f"The case is classified under {layer}."
        ),
    }


# -------------------- Validation --------------------
def validate_case(case):
    checks = []

    symptom = str(case.get("symptom", "")).lower()
    fault = str(case.get("expected_fault", "")).lower()
    evidence = str(case.get("show_outputs", "")).lower()

    def add_check(name, passed, reason):
        checks.append({
            "name": name,
            "passed": bool(passed),
            "reason": reason,
        })

    add_check(
        "Case ID",
        bool(str(case.get("case_id", "")).strip()),
        "Case identifier is present."
    )

    add_check(
        "Evidence",
        bool(evidence.strip()),
        "Command/output evidence is present."
    )

    # Basic deterministic consistency checks.
    if "down" in symptom:
        passed = ("down" in fault) or ("down" in evidence)
        add_check(
            "Interface State",
            passed,
            "Down-state evidence is consistent with the stated fault."
        )
    elif "vlan" in symptom or "vlan" in fault:
        passed = "vlan" in fault or "vlan" in evidence
        add_check(
            "VLAN Evidence",
            passed,
            "VLAN-related evidence is present."
        )
    else:
        add_check(
            "Fault Mapping",
            bool(fault.strip()),
            "An expected fault is supplied for the case."
        )

    add_check(
        "OSI Layer",
        bool(str(case.get("osi_layer", "")).strip()),
        "OSI layer classification is present."
    )

    return checks


def all_passed(checks):
    return all(item["passed"] for item in checks)


# -------------------- Sidebar --------------------
with st.sidebar:
    st.markdown(
        """
        <div class="brand">
            <div class="brand-title">◈ NetSage AI</div>
            <div class="brand-sub">Network Troubleshooting Assistant</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio(
        "Workspace",
        ["Overview", "Investigate Incident", "Audit Log"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.caption("SYSTEM")

    if cases.empty:
        st.markdown("**0** Cases")
        st.markdown("**0** Domains")
    else:
        st.markdown(f"**{len(cases)}** Cases")
        st.markdown(f"**{cases['domain'].nunique()}** Domains")

    st.markdown("")
    st.info("Demo mode — no live network changes are executed.")


# -------------------- Header --------------------
st.markdown(
    """
    <div class="topbar">
        <span style="color:#1769E0;font-weight:700">NetSage AI</span>
        <span class="muted">&nbsp; / &nbsp; Network Operations Workspace</span>
    </div>
    """,
    unsafe_allow_html=True,
)

if cases.empty:
    st.stop()


# ============================================================
# Overview
# ============================================================
if page == "Overview":
    st.markdown(
        '<div class="page-title">Overview</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="muted">A focused view of network incidents, validation status, and engineer decisions.</div>',
        unsafe_allow_html=True,
    )
    st.write("")

    audit = load_audit()
    open_count = int((cases["status"].astype(str).str.lower() == "open").sum())
    ai_recommendations = len(cases)
    engineer_decisions = len(audit)

    cols = st.columns(4)

    values = [
        ("Total Cases", len(cases)),
        ("Open Incidents", open_count),
        ("AI Recommendations", ai_recommendations),
        ("Engineer Decisions", engineer_decisions),
    ]

    for col, (label, value) in zip(cols, values):
        with col:
            st.markdown(
                f"""
                <div class="metric-box">
                    <div class="metric-label">{html.escape(label)}</div>
                    <div class="metric-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")

    c1, c2 = st.columns([1.35, 1])

    with c1:
        st.markdown(
            '<div class="card"><div class="section-title">Recent incidents</div>',
            unsafe_allow_html=True,
        )

        show = cases[
            ["case_id", "title", "severity", "domain", "osi_layer", "status"]
        ].head(8)

        st.dataframe(
            show,
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown(
            '<div class="card"><div class="section-title">Incidents by domain</div>',
            unsafe_allow_html=True,
        )

        domain_counts = (
            cases["domain"]
            .astype(str)
            .value_counts()
            .rename_axis("Domain")
            .reset_index(name="Cases")
        )

        st.bar_chart(domain_counts.set_index("Domain"))
        st.markdown("</div>", unsafe_allow_html=True)


# ============================================================
# Investigation
# ============================================================
elif page == "Investigate Incident":
    st.markdown(
        '<div class="page-title">Investigate Incident</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="muted">Review supplied evidence, inspect deterministic validation, then make the engineer decision.</div>',
        unsafe_allow_html=True,
    )
    st.write("")

    case_ids = cases["case_id"].astype(str).tolist()

    selected = st.selectbox(
        "Incident",
        case_ids,
        format_func=lambda x: (
            f"{x} — "
            f"{cases.loc[cases['case_id'].astype(str).eq(x), 'title'].iloc[0]}"
        ),
    )

    case = cases[
        cases["case_id"].astype(str).eq(selected)
    ].iloc[0].to_dict()

    result = diagnose(case)
    checks = validate_case(case)

    severity = str(case.get("severity", "Unknown"))
    severity_class = severity.lower() if severity.lower() in {
        "high", "medium", "low"
    } else "medium"

    st.markdown(
        f"""
        <div class="card">
            <div style="display:flex;justify-content:space-between;align-items:center">
                <div>
                    <b>{html.escape(str(case["case_id"]))}</b>
                    &nbsp; {html.escape(str(case["title"]))}
                    <div class="muted">
                        Created in demo dataset · Assigned to Network Engineer
                    </div>
                </div>
                <div>
                    <span class="pill {severity_class}">
                        {html.escape(severity)}
                    </span>
                    <span class="pill medium">
                        {html.escape(str(case.get("status", "Open")))}
                    </span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    left, right = st.columns(2)

    # ---------------- Incident evidence ----------------
    with left:
        st.markdown(
            '<div class="card"><div class="section-title">1. Incident Evidence</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f"**Symptom**  \n{html.escape(str(case.get('symptom', '')))}"
        )

        tab1, tab2, tab3 = st.tabs(
            ["Command Output", "Topology View", "Additional Notes"]
        )

        with tab1:
            outputs = [
                item.strip()
                for item in str(case.get("show_outputs", "")).split(";")
                if item.strip()
            ]

            if outputs:
                output = "\n".join(
                    [
                        f"Command/Evidence: {item}"
                        for item in outputs
                    ]
                )
            else:
                output = "No command output supplied."

            st.markdown(
                f'<div class="evidence">{html.escape(output)}</div>',
                unsafe_allow_html=True,
            )

        with tab2:
            st.info(
                str(case.get("topology_note", "No topology note supplied."))
            )
            st.caption(
                "Demo topology visualization is simplified; "
                "no live device is queried."
            )

        with tab3:
            st.write(
                f"Expected fault: **{case.get('expected_fault', '')}**"
            )
            st.write(
                f"Concept: **{case.get('concept_tag', '')}**"
            )
            st.write(
                f"OSI layer: **{case.get('osi_layer', '')}**"
            )

        st.markdown("</div>", unsafe_allow_html=True)

    # ---------------- AI diagnosis ----------------
    with right:
        st.markdown(
            '<div class="card"><div class="section-title">2. NetSage AI Diagnosis</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f"**Likely Root Cause**  \n{result['root_cause']}"
        )

        st.markdown("**Why NetSage AI thinks this**")
        st.markdown(
            f"- Supplied symptom: {case.get('symptom', '')}"
        )
        st.markdown(
            f"- Domain maps to **{result['domain']}**."
        )
        st.markdown(
            f"- OSI layer: **{result['osi_layer']}**."
        )

        st.markdown("**Recommended Fix**")
        st.code(result["recommended_fix"], language="text")

        st.markdown("**Next Best Command / Evidence (Optional)**")
        st.code(result["next_command"], language="text")

        st.progress(result["confidence"])
        st.markdown(
            f"**AI Confidence: {int(result['confidence'] * 100)}%**"
        )

        st.caption(result["safety_note"])

        st.markdown("</div>", unsafe_allow_html=True)

    st.write("")

    v1, v2 = st.columns(2)

    # ---------------- Validation ----------------
    with v1:
        st.markdown(
            '<div class="card"><div class="section-title">3. Rule-Based Validation</div>',
            unsafe_allow_html=True,
        )

        vc = st.columns(len(checks))

        for col, item in zip(vc, checks):
            with col:
                status = "✓" if item["passed"] else "!"
                st.metric(item["name"], status)

        if all_passed(checks):
            st.success(
                "All validation rules passed. "
                "Case is ready for engineer review."
            )
        else:
            st.warning(
                "Validation found an inconsistency. "
                "Review the evidence before approving."
            )

        st.markdown("</div>", unsafe_allow_html=True)

    # ---------------- Human decision ----------------
    with v2:
        st.markdown(
            '<div class="card"><div class="section-title">4. Engineer Review & Decision</div>',
            unsafe_allow_html=True,
        )

        decision = st.radio(
            "Decision",
            ["Approved", "Edited", "Rejected"],
            horizontal=True,
        )

        notes = st.text_area(
            "Engineer notes (optional)",
            placeholder="Enter observations or reason for your decision...",
            height=90,
        )

        if st.button(
            "Record Decision",
            type="primary",
            use_container_width=True,
        ):
            save_audit(
                {
                    "timestamp": datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    "case_id": case["case_id"],
                    "ai_recommendation": result["root_cause"],
                    "engineer_decision": decision,
                    "notes": notes,
                }
            )

            st.success(f"Decision recorded: {decision}")

        st.caption(
            "Every engineer decision is written to the audit log."
        )

        st.markdown("</div>", unsafe_allow_html=True)


# ============================================================
# Audit Log
# ============================================================
else:
    st.markdown(
        '<div class="page-title">Audit Log</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="muted">Human decisions remain separate from the diagnostic engine.</div>',
        unsafe_allow_html=True,
    )
    st.write("")

    audit = load_audit()

    if audit.empty:
        st.info(
            "No engineer decisions have been recorded yet. "
            "Investigate a case and record a decision."
        )
    else:
        audit["timestamp"] = audit["timestamp"].astype(str)

        st.dataframe(
            audit.sort_values(
                "timestamp",
                ascending=False,
            ),
            use_container_width=True,
            hide_index=True,
        )
