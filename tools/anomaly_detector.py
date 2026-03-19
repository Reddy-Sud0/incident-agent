import numpy as np

def detect_anomalies(
    series: list[dict],
    column: str,
    method: str = "zscore",
    threshold: float = 2.5
) -> list[dict]:
    """
    Detect anomalous values in a time series column.
    method: "zscore" or "iqr"
    Returns: list of anomaly rows with added fields:
             {z_score, is_anomaly, anomaly_label, row_number}
    row_number matches CSV row for evidence citation.
    """
    if not series:
        return []
        
    try:
        values = [float(row[column]) for row in series]
        n_values = len(values)
        if n_values == 0:
            return []
            
        anomalies = []
        
        if method == "zscore":
            if n_values < 2:
                # Need at least variance
                mean_val = np.mean(values)
                std_dev = 0
            else:
                mean_val = np.mean(values)
                std_dev = np.std(values)
                
            for i, row in enumerate(series):
                val = float(row[column])
                if std_dev == 0:
                    z = 0.0
                else:
                    z = (val - mean_val) / std_dev
                    
                is_anom = abs(z) > threshold
                
                if is_anom:
                    anom_row = dict(row)
                    anom_row["z_score"] = float(z)
                    anom_row["is_anomaly"] = True
                    anom_row["anomaly_label"] = "HIGH" if z > 0 else "LOW"
                    anom_row["row_number"] = i + 2 # +2 considering header and 0-indexing
                    anomalies.append(anom_row)
                    
        elif method == "iqr":
            q1 = np.percentile(values, 25)
            q3 = np.percentile(values, 75)
            iqr = q3 - q1
            lower_bound = q1 - (threshold * iqr)
            upper_bound = q3 + (threshold * iqr)
            
            for i, row in enumerate(series):
                val = float(row[column])
                is_anom = val < lower_bound or val > upper_bound
                
                if is_anom:
                    anom_row = dict(row)
                    anom_row["z_score"] = 0.0 # not applicable for IQR but keeping schema consistent
                    anom_row["is_anomaly"] = True
                    anom_row["anomaly_label"] = "HIGH" if val > upper_bound else "LOW"
                    anom_row["row_number"] = i + 2
                    anomalies.append(anom_row)
                    
        return anomalies
        
    except Exception:
        return []
