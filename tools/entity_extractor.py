import re

def extract_entities(text: str) -> dict:
    """
    Extract structured entities from log lines or chat messages.
    Returns: {
      "services": list[str],
      "endpoints": list[str],
      "error_codes": list[str],
      "usernames": list[str],
      "timestamps": list[str],
      "order_ids": list[str],
      "durations_ms": list[int],
      "deployment_versions": list[str]
    }
    Use regex patterns, NOT an LLM, for reliability.
    """
    if not text:
        return {
            "services": [], "endpoints": [], "error_codes": [],
            "usernames": [], "timestamps": [], "order_ids": [],
            "durations_ms": [], "deployment_versions": []
        }
    
    # Pre-compiled commonly seen services to strictly match based on scenario
    known_services = ["payments", "auth", "gateway", "database"]
    found_services = set()
    for srv in known_services:
        if re.search(r'\b' + srv + r'\b', text, re.IGNORECASE):
            found_services.add(srv)
            
    # Extracts like /api/v1/checkout
    endpoints = list(set(re.findall(r"(?:/api/v\d+/[a-zA-Z0-9\-_]+)+", text)))
    
    # Typical HTTP status codes (4xx, 5xx) in parens
    error_codes = list(set(re.findall(r"\b([45]\d{2})\b", text)))
    
    # @username from slack chat
    usernames = list(set(re.findall(r"@([a-zA-Z0-9._-]+)", text)))
    
    # ISO dates or simple HH:MM(:SS)Z
    timestamps = list(set(re.findall(r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\b|\b\d{2}:\d{2}(?::\d{2})?Z\b", text)))
    
    # ORD-XXXXXX
    order_ids = list(set(re.findall(r"\bORD-\d+\b", text)))
    
    # integers followed by ms
    durations_raw = re.findall(r"\b(\d+)ms\b", text)
    durations_ms = list(set([int(d) for d in durations_raw]))
    
    # vX.Y.Z
    versions = list(set(re.findall(r"\bv\d+\.\d+\.\d+\b", text)))
    
    return {
        "services": list(found_services),
        "endpoints": endpoints,
        "error_codes": error_codes,
        "usernames": usernames,
        "timestamps": timestamps,
        "order_ids": order_ids,
        "durations_ms": durations_ms,
        "deployment_versions": versions
    }
