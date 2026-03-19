#!/usr/bin/env python3
"""
Incident Response Agent
Usage: python main.py [--input-dir PATH] [--output-dir PATH] [--verbose]
"""

import argparse
import sys
import os
import json
from pathlib import Path

from tools.file_loader import load_file
from graph import build_graph, IncidentState

def main():
    parser = argparse.ArgumentParser(description="Incident Response Agent")
    parser.add_argument("--input-dir", default=".", help="Directory containing input files")
    parser.add_argument("--output-dir", default="output", help="Directory for output files")
    parser.add_argument("--verbose", action="store_true", help="Print verbose logs")
    
    args = parser.parse_args()
    
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    
    # 2. Load all 5 input files using file_loader tool
    alerts_path = str(input_dir / "alerts.json")
    metrics_path = str(input_dir / "metrics.csv")
    chat_path = str(input_dir / "chat.txt")
    runbook_path = str(input_dir / "runbook.md")
    
    alerts = load_file(alerts_path, "json") or []
    metrics = load_file(metrics_path, "csv") or []
    chat = load_file(chat_path, "text") or ""
    runbook = load_file(runbook_path, "text") or ""
    
    logs = {}
    logs_dir = input_dir / "logs"
    if logs_dir.exists():
        for log_file in logs_dir.glob("*.log"):
            logs[log_file.stem] = load_file(str(log_file), "text") or ""
            
    # 3. Build initial IncidentState with loaded data
    initial_state: IncidentState = {
        "alerts": alerts,
        "metrics": metrics,
        "logs": logs,
        "chat": chat,
        "runbook": runbook,
        "impacted_services": [],
        "severity": "",
        "estimated_start_time": "",
        "severity_justification": "",
        "start_time_evidence": "",
        "timeline": [],
        "evidence_index": [],
        "hypotheses": [],
        "verification_status": "",
        "verification_notes": [],
        "retry_count": 0,
        "incident_report": "",
        "action_items": [],
        "errors": []
    }
    
    # 4. Build and run the LangGraph
    if args.verbose:
        print("Building graph...")
        
    graph = build_graph()
    
    if args.verbose:
        print("Running agent pipeline...")
        
    try:
        # LangGraph invoke
        final_state = graph.invoke(initial_state)
    except Exception as e:
        print(f"Error executing graph: {e}")
        sys.exit(1)
        
    # 5 & 6 handled by report_generator node which saves to output/ directory
    # 7. Print to stdout
    print(f"Severity detected: {final_state.get('severity', 'Unknown')}")
    print(f"Services impacted: {', '.join(final_state.get('impacted_services', []))}")
    print(f"Timeline event count: {len(final_state.get('timeline', []))}")
    print(f"Verification status: {final_state.get('verification_status', 'Unknown')}")
    
    # Evidence coverage %
    timeline = final_state.get('timeline', [])
    cov = 0
    if timeline:
        cited_events = sum(1 for e in timeline if e.get("evidence_ref"))
        cov = int((cited_events / len(timeline)) * 100)
    print(f"Evidence coverage: {cov}%")
    
    print(f"Output files: {output_dir / 'incident_report.md'}, {output_dir / 'action_items.json'}")
    
    if final_state.get("errors"):
        print(f"Warnings/Errors occurred: {final_state.get('errors')}")
        
    # 8. Exit code 0 on success, 1 on failure
    if final_state.get("verification_status") == "fail":
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()
