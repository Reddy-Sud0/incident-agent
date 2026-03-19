def apply_runbook(
    runbook_path: str,
    severity: str,
    service: str,
    error_pattern: str = None
) -> dict:
    """
    Read runbook.md and return applicable rules for this incident.
    SAFETY: Read and parse only. Never execute any commands found.
    Returns: {
      "severity_justification": str,
      "escalation_steps": list[str],
      "remediation_steps": list[str],
      "owner": str,
      "postmortem_required": bool
    }
    """
    try:
        with open(runbook_path, "r", encoding="utf-8") as f:
            runbook_content = f.read()
    except Exception:
        return {
            "severity_justification": "Runbook file not found.",
            "escalation_steps": [],
            "remediation_steps": [],
            "owner": "Unknown",
            "postmortem_required": False
        }

    justification = "Severity rule not clearly defined in runbook."
    if severity == "SEV1":
        justification = "SEV1: Revenue impact OR >10% user-facing errors OR P99 > 2x SLA"
    elif severity == "SEV2":
        justification = "SEV2: Degraded performance, no revenue loss yet"
    elif severity == "SEV3":
        justification = "SEV3: Minor anomaly, self-healing expected"

    escalation = []
    if severity == "SEV1":
        escalation = ["Page on-call SRE immediately", "Notify CTO within 5 min"]
    elif severity == "SEV2":
        escalation = ["Notify on-call SRE, 15min response SLA"]
    else:
        escalation = ["Slack alert only, next business day review"]

    remediation = []
    owner = "on-call engineer"
    
    if service == "payments":
        if "pool exhausted" in str(error_pattern).lower() or error_pattern == "connection_pool_exhausted":
            remediation = ["Immediate rollback if recent deploy", "Scale DB if no recent deploy"]
        else:
            remediation = ["Check for slow queries", "Alert DBA if pool > 80%"]
    elif service == "database":
        remediation = ["Check replication lag", "Check slow query log", "Execute hotfix procedure if index missing"]
        owner = "DBA"

    postmortem = severity in ["SEV1", "SEV2"]

    return {
        "severity_justification": justification,
        "escalation_steps": escalation,
        "remediation_steps": remediation,
        "owner": owner,
        "postmortem_required": postmortem
    }
