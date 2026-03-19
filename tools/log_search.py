import re
from datetime import datetime

def search_logs(
    log_path: str,
    keyword: str = None,
    regex_pattern: str = None,
    time_range: tuple[str, str] = None,
    level: str = None
) -> list[dict]:
    """
    Search log files by keyword, regex, time range, or log level.
    Returns: list of {line_no: int, timestamp: str, level: str, 
                       text: str, service: str}
    time_range: (start_iso, end_iso) strings
    """
    results = []
    try:
        with open(log_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except Exception:
        return []

    service = log_path.split("/")[-1].split(".")[0]
    
    start_dt = None
    end_dt = None
    if time_range:
        try:
            start_dt = datetime.fromisoformat(time_range[0].replace("Z", "+00:00"))
            end_dt = datetime.fromisoformat(time_range[1].replace("Z", "+00:00"))
        except:
            pass

    for i, line in enumerate(lines):
        line_no = i + 1
        
        # Parse timestamp
        # Format: [10:38:14Z] WARN  ...
        match = re.search(r"\[(.*?)Z\]\s+(\w+)\s+(.*)", line)
        if not match:
            continue
            
        time_str, _level, text = match.groups()
        # Create full ISO for timestamp parsing
        # Assume 2026-01-17 based on scenario
        iso_str = f"2026-01-17T{time_str}+00:00"
        
        try:
            log_dt = datetime.fromisoformat(iso_str)
        except:
            continue

        if start_dt and end_dt and not (start_dt <= log_dt <= end_dt):
            continue
            
        if level and level.upper() != _level.upper():
            continue
            
        if keyword and keyword.lower() not in text.lower():
            continue
            
        if regex_pattern and not re.search(regex_pattern, text):
            continue
            
        results.append({
            "line_no": line_no,
            "timestamp": f"2026-01-17T{time_str}Z",
            "level": _level,
            "text": text,
            "service": service
        })
        
    return results
