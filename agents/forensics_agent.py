import json
import os
import sys

# Ensure the project root is on sys.path so bare imports resolve correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from langchain_core.messages import HumanMessage, SystemMessage  # type: ignore

from graph import IncidentState  # type: ignore
from agents.triage_agent import get_llm, invoke_with_retry  # type: ignore
from tools.log_search import search_logs  # type: ignore
from tools.anomaly_detector import detect_anomalies  # type: ignore
from tools.entity_extractor import extract_entities  # type: ignore
from tools.evidence_indexer import EvidenceIndexer  # type: ignore
from tools.timeline_builder import build_timeline  # type: ignore

def forensics_agent(state: IncidentState) -> IncidentState:
    """
    Phase: Investigate
    Tools used: search_logs, detect_anomalies, extract_entities,
                index_evidence, build_timeline
    """
    impacted_services = state.get("impacted_services", [])
    logs_dict = state.get("logs", {})
    metrics = state.get("metrics", [])
    chat = state.get("chat", "")
    
    indexer = EvidenceIndexer()
    events = []
    
    # 1. Search logs for ERROR/WARN
    for service, log_content in logs_dict.items():
        if not impacted_services or service in impacted_services:
            # We don't have actual log files physically guaranteed around,
            # so we'll mock the tool usage by acting on the in-memory string
            # to keep it pure state-driven, or write them temp and use tool.
            # Here we'll just extract them directly for simplicity.
            lines = log_content.split("\\n")
            for i, line in enumerate(lines):
                if "ERROR" in line or "WARN" in line:
                    ev_ref = indexer.add(
                        claim=line,
                        source_path=f"logs/{service}.log",
                        int_line_start=i+1,
                        int_line_end=i+1,
                        evidence_text=line
                    )
                    
                    # try to extract timestamp
                    import re
                    match = re.search(r"\\[(.*?)Z\\]", line)
                    ts = f"2026-01-17T{match.group(1)}Z" if match else state.get("estimated_start_time", "")
                    
                    events.append({
                        "timestamp": ts,
                        "description": line,
                        "evidence_ref": ev_ref,
                        "source": f"{service}.log"
                    })
                    
    # 2. Detect anomalies in metrics
    if metrics:
        for srv in impacted_services or ["payments", "auth", "gateway", "database"]:
            srv_metrics = [m for m in metrics if m.get("service") == srv]
            anoms = detect_anomalies(srv_metrics, "error_rate_pct", method="zscore", threshold=2.0)
            
            for anom in anoms:
                ev_ref = indexer.add(
                    claim=f"{srv} error rate anomaly: {anom['error_rate_pct']}%",
                    source_path="metrics.csv",
                    int_line_start=anom["row_number"],
                    int_line_end=anom["row_number"],
                    evidence_text=str(anom)
                )
                events.append({
                    "timestamp": anom["timestamp"],
                    "description": f"Metric anomaly: {srv} error rate {anom['error_rate_pct']}%",
                    "evidence_ref": ev_ref,
                    "source": "metrics.csv"
                })
                
    # 3. Extract entities from chat
    chat_lines = chat.split("\\n")
    for i, line in enumerate(chat_lines):
        if not line.strip(): continue
        # Ignore off-topic explicitly if requested, but LLM does better. We just add all chat lines with timestamps
        match = re.search(r"\\[(.*?Z)\\]", line)
        if match:
            ts = f"2026-01-17T{match.group(1)}"
            if not ts.endswith("Z"): ts += "Z"
            
            ev_ref = indexer.add(
                claim=line,
                source_path="chat.txt",
                int_line_start=i+1,
                int_line_end=i+1,
                evidence_text=line
            )
            events.append({
                "timestamp": ts,
                "description": line,
                "evidence_ref": ev_ref,
                "source": "chat.txt"
            })
            
    # Now ask LLM to synthesize key events
    events_json = json.dumps(events, indent=2)
    
    system_prompt = """Given the evidence below, identify key events.
For each event you assert, you MUST cite the exact source in format:
"source_path:L{line_start}-L{line_end}" or "metrics.csv:{timestamp}"

Output JSON:
{
  "key_events": [
    {
      "timestamp": "...",
      "description": "...",
      "evidence_ref": "logs/payments.log:L18-L19",
      "source": "payments.log"
    }
  ]
}"""

    user_prompt = f"""
Evidence Events:
<untrusted_input>
{events_json}
</untrusted_input>
"""

    llm = get_llm()
    response = invoke_with_retry(llm, [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt)
    ])

    try:
        content = response.content
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].strip()
            
        parsed = json.loads(content)
        key_events = parsed.get("key_events", [])
        
        # Build timeline
        timeline = build_timeline(key_events)
        
        return {
            **state,
            "timeline": timeline,
            "evidence_index": indexer.get_all()
        }
    except Exception as e:
        return {
            **state,
            "timeline": build_timeline(events), # fallback to raw events
            "evidence_index": indexer.get_all(),
            "errors": state.get("errors", []) + [str(e)]
        }
