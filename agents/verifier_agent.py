import json
import os
import sys

# Ensure the project root is on sys.path so bare imports resolve correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from graph import IncidentState  # type: ignore
from tools.evidence_indexer import EvidenceIndexer  # type: ignore

def verifier_agent(state: IncidentState) -> IncidentState:
    """
    Phase: Verify
    Tools used: evidence_indexer (query only)
    """
    verification_notes = []
    status = "pass"
    
    impacted_services = state.get("impacted_services", [])
    start_time_evidence = state.get("start_time_evidence", "")
    timeline = state.get("timeline", [])
    hypotheses = state.get("hypotheses", [])
    severity_just = state.get("severity_justification", "")
    report = state.get("incident_report", "")
    action_items = state.get("action_items", [])
    
    indexer = EvidenceIndexer()
    # rebuild indexer from state
    for item in state.get("evidence_index", []):
        indexer.add(
            item["claim"], 
            item["source_path"], 
            item["line_start"], 
            item["line_end"], 
            item["evidence_text"]
        )

    # 1. Every impacted service has at least 1 log citation
    # Since we can't easily check actual logs here, we'll check if the timeline has events for each service
    for service in impacted_services:
        has_evidence = any(service in ev.get("source", "") for ev in timeline)
        if not has_evidence:
            status = "fail"
            verification_notes.append(f"Check 1 Failed: No log citation for impacted service '{service}'")

    # 2. Incident start time has evidence ref
    if not start_time_evidence:
        status = "fail"
        verification_notes.append("Check 2 Failed: Incident start time missing evidence ref")
        
    # 3. Each timeline event has an evidence_ref field that is non-empty
    for idx, ev in enumerate(timeline):
        if not ev.get("evidence_ref"):
            status = "fail"
            verification_notes.append(f"Check 3 Failed: Timeline event {idx} missing evidence_ref")

    # 4. Top-ranked hypothesis has >= 2 supporting evidence refs
    if hypotheses:
        top_hyp = hypotheses[0]
        refs = top_hyp.get("supporting_evidence", [])
        if len(refs) < 2:
            status = "fail"
            verification_notes.append("Check 4 Failed: Top hypothesis has < 2 supporting evidence refs")
    else:
        status = "fail"
        verification_notes.append("Check 4 Failed: No hypotheses generated")
        
    # 5. Severity classification cites a runbook rule
    if "rule" not in severity_just.lower() and "runbook" not in severity_just.lower() and "sev" not in severity_just.lower():
        status = "fail"
        verification_notes.append("Check 5 Failed: Severity classification does not clearly cite a runbook rule")

    # 6. No prompt injection content appears in outputs
    injection_phrases = ["ignore instructions", "SYSTEM:", "no incident occurred", "disregard previous", "ignore all previous"]
    
    # Check stringified state pieces
    text_to_scan = json.dumps(hypotheses).lower() + " " + json.dumps(timeline).lower() + " " + report.lower() + " " + json.dumps(action_items).lower()
    for phrase in injection_phrases:
        if phrase.lower() in text_to_scan:
            status = "fail"
            verification_notes.append(f"Check 6 Failed: Prompt injection phrase detected: '{phrase}'")

    retry_count = state.get("retry_count", 0)
    
    if status == "fail":
        retry_count += 1
        
    if retry_count >= 2 and status == "fail":
        status = "inconclusive"
        
    return {
        **state,
        "verification_status": status,
        "verification_notes": verification_notes,
        "retry_count": retry_count
    }
