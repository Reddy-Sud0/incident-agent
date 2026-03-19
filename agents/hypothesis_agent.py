import json
import os
import sys

# Ensure the project root is on sys.path so bare imports resolve correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from langchain_core.messages import HumanMessage, SystemMessage  # type: ignore
from graph import IncidentState  # type: ignore
from agents.triage_agent import get_llm, invoke_with_retry  # type: ignore
from tools.log_search import search_logs  # type: ignore

def hypothesis_agent(state: IncidentState) -> IncidentState:
    """
    Phase: Hypothesize
    Tools used: search_logs (for verification queries), 
                detect_anomalies (to confirm pattern)
    """
    timeline = state.get("timeline", [])
    impacted_services = state.get("impacted_services", [])
    
    # We want exactly 3 hypotheses based on the gathered evidence timeline
    timeline_json = json.dumps(timeline, indent=2)
    
    system_prompt = """Generate exactly 3 hypotheses, ranked by confidence.
For each hypothesis:
1. State the theory clearly
2. List supporting evidence refs
3. List contradicting evidence if any
4. Assign confidence: "high" | "medium" | "low"
5. Attempt to verify using tool calls (e.g. search for 
   the specific error pattern the hypothesis predicts)

Output JSON:
{
  "hypotheses": [
    {
      "rank": 1,
      "theory": "...",
      "confidence": "high",
      "supporting_evidence": ["logs/payments.log:L15", "chat.txt:L8"],
      "contradicting_evidence": [],
      "verification_query": "search_logs(keyword='full table scan')",
      "verified": true
    }
  ]
}"""

    user_prompt = f"""
Timeline Evidence:
<untrusted_input>
{timeline_json}
</untrusted_input>

Impacted Services: {impacted_services}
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
        hypotheses = parsed.get("hypotheses", [])
        
        return {
            **state,
            "hypotheses": hypotheses
        }
    except Exception as e:
        return {
            **state,
            "hypotheses": [],
            "errors": state.get("errors", []) + [str(e)]
        }
