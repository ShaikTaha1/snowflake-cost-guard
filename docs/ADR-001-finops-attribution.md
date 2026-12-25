# ADR-001: Warehouse FinOps Heuristic Scoring Model

- **Status:** Accepted
- **Owner:** Taha Shaik
- **Scope:** `snowflake-cost-guard`

## Context

Cloud warehouse bills spike quietly from a handful of unpruned `SELECT *` queries, remote disk spilling, or oversized warehouses running tiny scans. Teams need an offline, CI-ready analyzer over exported `QUERY_HISTORY` CSV logs with zero live warehouse credentials.

## Decision

Estimate query credits from standard Snowflake warehouse size multipliers (`XSMALL=1` through `2XLARGE=32` credits/hr × `execution_seconds / 3600`) and pair cost attribution with deterministic anti-pattern rules (`SELECT_STAR`, `CROSS_JOIN`, `POOR_PARTITION_PRUNING >= 80%`, `REMOTE_DISK_SPILL > 0`, `OVERSIZED_WAREHOUSE`).

## Limitations

Snowflake bills at the **warehouse-active second** (including 60-second minimum / idle auto-suspend), shared across concurrent queries. This per-query linear attribution is a conservative **relative ranking signal** for prioritization rather than an exact invoice reconciliation.
