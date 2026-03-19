# Incident Response Runbook

## 1. Severity Classification
- SEV1: Revenue impact OR >10% user-facing errors OR P99 > 2x SLA
- SEV2: Degraded performance, no revenue loss yet
- SEV3: Minor anomaly, self-healing expected

## 2. Escalation Policy
- SEV1: Page on-call SRE immediately + notify CTO within 5 min
- SEV2: Notify on-call SRE, 15min response SLA
- SEV3: Slack alert only, next business day review

## 3. Payment Service Playbook
- If DB connection pool > 80%: alert DBA, check for slow queries
- If pool exhausted: immediate rollback if recent deploy, else scale DB
- Query to find slow queries: (document only - do NOT execute)

## 4. Database Playbook
- Check replication lag, check slow query log
- Index missing: hotfix procedure

## 5. Rollback Procedure
- Trigger: error_rate > 20% post-deploy within 2hrs
- Command: (document only - do NOT execute)
- Owner: on-call engineer

## 6. Post-Incident
- Postmortem required for all SEV1/SEV2
- 5-whys template included
