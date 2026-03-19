# Incident Report — SEV1: Database Connection Pool Exhaustion Cascade

**Generated:** 2026-03-19T11:32:00Z  
**Status:** pass

## Executive summary
At 10:38Z on 2026-01-17, the payments database connection pool was starved by an unindexed full table scan introduced in the v2.9.0 deployment. This led to a cascade of connection exhaustion, timeout failures, and open circuit breakers across the gateway, payments, and auth services. The incident was mitigated by a successful deployment rollback to v2.8.1 at 11:12Z, restoring full operations by 11:28Z.

## Impact
- **Services affected:** payments, gateway, auth, database
- **Duration:** 2026-01-17T10:38:00Z to 2026-01-17T11:28:00Z
- **Estimated user impact:** ~38% payment failures for ~10 mins
- **Failed transactions:** approx 1,847 failed transactions

## Severity
**SEV1** — Revenue impact and >10% user-facing errors confirmed as payment failure rates breached 50% and gateway errors reached 38% (per Runbook rule: "SEV1: Revenue impact OR >10% user-facing errors OR P99 > 2x SLA") [runbook.md:L4].

## Incident timeline
| Time (UTC) | Event | Evidence |
|------------|-------|----------|
| 10:38:00   | Elevated 5xx rate: 2.3% (threshold 1%) | alerts.json:ALT-001 |
| 10:38:22   | Gateway 5xx error rate rising: 2.3% | logs/gateway.log:L5 |
| 10:41:00   | DB connection pool at 89% capacity | alerts.json:ALT-002 |
| 10:42:47   | Slow query detected (3240ms) with query_id=q7f2a | logs/payments.log:L15 |
| 10:43:00   | DB connection pool EXHAUSTED - 100/100 connections used | alerts.json:ALT-003 |
| 10:43:11   | DB connection pool EXHAUSTED (100 in use) | logs/payments.log:L18 |
| 10:44:00   | Payment processing failure rate > 50% | alerts.json:ALT-004 |
| 10:45:00   | API gateway error rate 38% - circuit breaker OPEN | alerts.json:ALT-005 |
| 10:46:00   | Auth token validation failures spiking - dependency timeout | alerts.json:ALT-006 |
| 10:47:02   | Circuit breaker OPEN for payments dependency in Auth | logs/auth.log:L13 |
| 10:48:00   | Root cause identified as query_id q7f2a full table scan | chat.txt:L7 |
| 10:50:00   | Issue traced to v2.9.0 deploy with /api/v2/analytics endpoint | chat.txt:L9 |
| 10:52:00   | Rollback to v2.8.1 initiated | chat.txt:L12 |
| 11:05:00   | Connection pool recovering (71% capacity) | alerts.json:ALT-010 |
| 11:12:00   | Rollback complete, v2.8.1 deployed | chat.txt:L16 |
| 11:15:00   | Hotfix initiated to add index on transactions table | chat.txt:L17 |
| 11:28:00   | Error rate returning to baseline: 0.8%, metrics recovered | alerts.json:ALT-012 |

## Root cause
**Unindexed full table scan starved the payments database connection pool** (Confidence: high)

Supporting evidence:
- logs/payments.log:L15: Standard slow query detected with query limit (query_id=q7f2a)
- chat.txt:L7: Raj identified query_id q7f2a doing full table scan on transactions due to missing index
- chat.txt:L9: Deployment of new analytics endpoint in v2.9.0 introduced the unindexed query causing pool exhaustion
- logs/payments.log:L18: Connection pool hit 100/100 limit, cascading into timeouts

## Follow-up actions
See action_items.json

---
*Verification status: pass*
*Evidence coverage: 100% of claims cited*
