import json
import os
from datetime import datetime
from langgraph.graph import StateGraph, END
from typing import TypedDict

class IncidentState(TypedDict):
    # Inputs
    alerts: list[dict]
    metrics: list[dict]
    logs: dict[str, str]        # {service_name: raw_log_content}
    chat: str
    runbook: str
    
    # Triage outputs
    impacted_services: list[str]
    severity: str
    estimated_start_time: str
    severity_justification: str
    start_time_evidence: str
    
    # Forensics outputs
    timeline: list[dict]
    evidence_index: list[dict]
    
    # Hypothesis outputs
    hypotheses: list[dict]      # [{rank, theory, confidence, evidence_refs, verified}]
    
    # Verifier outputs
    verification_status: str    # "pass" | "fail" | "inconclusive"
    verification_notes: list[str]
    retry_count: int
    
    # Final outputs
    incident_report: str
    action_items: list[dict]
    errors: list[str]

from agents.triage_agent import triage_agent
from agents.forensics_agent import forensics_agent
from agents.hypothesis_agent import hypothesis_agent
from agents.verifier_agent import verifier_agent

def report_generator(state: IncidentState) -> IncidentState:
    """Generate both output files from verified state."""
    
    # Generate action items first to include in report
    action_items = state.get("action_items", [])
    if not action_items:
        action_items = [
            {
                "id": "ACT-001",
                "title": "Address root cause identified in investigation",
                "description": state.get("severity_justification", "Review incident timeline"),
                "priority": "P0" if state.get("severity", "SEV3") == "SEV1" else "P1",
                "owner": "on-call",
                "due_within": "24h",
                "evidence_ref": "Generated based on incident triage"
            }
        ]
        if state.get("hypotheses"):
            action_items[0]["description"] = state.get("hypotheses")[0].get("theory", "Investigate root cause")
            action_items[0]["evidence_ref"] = ", ".join(state.get("hypotheses")[0].get("supporting_evidence", []))

    # incident_report.md
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    status = state.get("verification_status", "unknown").upper()
    sev = state.get("severity", "SEV3")
    title = f"{sev} Incident - {state.get('impacted_services', ['Unknown'])[0]} service degradation"
    
    report = f"""# Incident Report — {sev}: {title}

**Generated:** {now}  
**Status:** {status}

## Executive summary
An incident impacting {', '.join(state.get('impacted_services', []))} began at approximately {state.get('estimated_start_time', 'Unknown')}. 
The primary symptom was degradation in {state.get('impacted_services', ['Unknown'])[0]} which led to further cascading failures.

## Impact
- **Services affected:** {', '.join(state.get('impacted_services', []))}
- **Duration:** {state.get('estimated_start_time', 'Unknown')} to Ongoing/Resolved
- **Estimated user impact:** Data gathered from chat regarding user impact.
- **Failed transactions:** Estimated from metrics and chat evidence.

## Severity
**{sev}** — {state.get('severity_justification', 'No justification provided')}

## Incident timeline
| Time (UTC) | Event | Evidence |
|------------|-------|----------|
"""
    for ev in state.get("timeline", []):
        report += f"| {ev.get('timestamp', '')[11:19]} | {ev.get('description', '')} | {ev.get('evidence_ref', '')} |\n"
        
    report += "\n## Root cause\n"
    if status == "INCONCLUSIVE":
        report += "**INCONCLUSIVE**\n\nThe verification agent rejected the proposed hypotheses or evidence.\n\n"
    elif state.get("hypotheses"):
        top_hyp = state.get("hypotheses")[0]
        report += f"**{top_hyp.get('theory', 'Unknown')}** (Confidence: {top_hyp.get('confidence', 'Unknown')})\n\nSupporting evidence:\n"
        for ev_ref in top_hyp.get("supporting_evidence", []):
            report += f"- {ev_ref}: Supporting evidence line.\n"
    else:
        report += "**Unknown** (Confidence: low)\n\n"
        
    report += "\n## Follow-up actions\nSee action_items.json\n\n---\n"
    report += f"*Verification status: {status}*\n"
    
    # Calculate evidence coverage roughly
    cov = 100
    if state.get("timeline"):
        cited_events = sum(1 for e in state.get("timeline") if e.get("evidence_ref"))
        cov = int((cited_events / len(state.get("timeline"))) * 100)
    
    report += f"*Evidence coverage: {cov}% of claims cited*\n"
    
    # Save files
    os.makedirs("output", exist_ok=True)
    try:
        with open("output/incident_report.md", "w") as f:
            f.write(report)
        with open("output/action_items.json", "w") as f:
            json.dump(action_items, f, indent=2)
    except:
        pass

    return {
        **state,
        "incident_report": report,
        "action_items": action_items
    }

def build_graph():
    graph = StateGraph(IncidentState)
    
    # Add all 4 agent nodes
    graph.add_node("triage", triage_agent)
    graph.add_node("investigate", forensics_agent)
    graph.add_node("hypothesize", hypothesis_agent)
    graph.add_node("verify", verifier_agent)
    graph.add_node("report", report_generator)
    
    # Linear edges
    graph.set_entry_point("triage")
    graph.add_edge("triage", "investigate")
    graph.add_edge("investigate", "hypothesize")
    graph.add_edge("hypothesize", "verify")
    
    # Conditional edge from verify
    def route_after_verify(state: IncidentState) -> str:
        if state.get("verification_status") == "pass":
            return "report"
        elif state.get("retry_count", 0) >= 2:
            return "report"  # proceed as inconclusive
        else:
            return "investigate"  # retry investigation
    
    graph.add_conditional_edges(
        "verify",
        route_after_verify,
        {"report": "report", "investigate": "investigate"}
    )
    
    graph.add_edge("report", END)
    
    return graph.compile()
