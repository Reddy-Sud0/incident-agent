def build_timeline(events: list[dict]) -> list[dict]:
    """
    Input: list of {
        timestamp: str (ISO-8601),
        description: str,
        evidence_ref: str,  (e.g. "logs/payments.log:L18-L19")
        source: str,        (e.g. "payments.log", "metrics.csv", "chat.txt")
        severity: str       (optional)
    }
    Output: sorted, deduplicated timeline list.
    Dedup: merge events within 30 seconds with same description prefix.
    """
    if not events:
        return []
        
    # Sort events by timestamp string (ISO 8601 sorts alphabetically nicely)
    sorted_events = sorted(events, key=lambda x: x.get("timestamp", ""))
    
    deduped_timeline = []
    
    from datetime import datetime
    
    for event in sorted_events:
        if not deduped_timeline:
            deduped_timeline.append(event)
            continue
            
        prev_event = deduped_timeline[-1]
        try:
            prev_time_str = prev_event["timestamp"].replace("Z", "+00:00")
            curr_time_str = event["timestamp"].replace("Z", "+00:00")
            
            t1 = datetime.fromisoformat(prev_time_str)
            t2 = datetime.fromisoformat(curr_time_str)
            
            diff = abs((t2 - t1).total_seconds())
            
            # Simple prefix check for similarity
            prefix_len = min(20, len(event["description"]), len(prev_event["description"]))
            same_prefix = (event["description"][:prefix_len].lower() == 
                           prev_event["description"][:prefix_len].lower())
                           
            if diff <= 30 and same_prefix:
                # Merge: keep earliest timestamp, append evidence
                if event.get("evidence_ref") and event["evidence_ref"] not in prev_event.get("evidence_ref", ""):
                    prev_ev_ref = prev_event.get("evidence_ref", "")
                    if prev_ev_ref:
                        prev_event["evidence_ref"] = f"{prev_ev_ref}, {event['evidence_ref']}"
                    else:
                        prev_event["evidence_ref"] = event["evidence_ref"]
            else:
                deduped_timeline.append(event)
        except Exception:
            # If parsing fails, just append
            deduped_timeline.append(event)
            
    return deduped_timeline
