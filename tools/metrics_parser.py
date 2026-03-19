import csv
from datetime import datetime

def parse_metrics(
    csv_path: str,
    service: str = None,
    time_range: tuple[str, str] = None,
    columns: list[str] = None
) -> list[dict]:
    """
    Parse metrics CSV into time series list.
    Returns: list of {timestamp, service, latency_p99_ms, 
                       error_rate_pct, throughput_rps}
    Filters by service and/or time range if provided.
    """
    results = []
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            start_dt = None
            end_dt = None
            if time_range:
                try:
                    start_dt = datetime.fromisoformat(time_range[0].replace("Z", "+00:00"))
                    end_dt = datetime.fromisoformat(time_range[1].replace("Z", "+00:00"))
                except:
                    pass

            for row in reader:
                if service and row["service"] != service:
                    continue
                
                if start_dt and end_dt:
                    try:
                        row_dt = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
                        if not (start_dt <= row_dt <= end_dt):
                            continue
                    except:
                        pass
                
                parsed_row = {
                    "timestamp": row["timestamp"],
                    "service": row["service"],
                    "latency_p99_ms": float(row["latency_p99_ms"]),
                    "error_rate_pct": float(row["error_rate_pct"]),
                    "throughput_rps": float(row["throughput_rps"])
                }
                
                if columns:
                    parsed_row = {k: v for k, v in parsed_row.items() if k in columns}
                    
                results.append(parsed_row)
                
    except Exception:
        pass
        
    return results
