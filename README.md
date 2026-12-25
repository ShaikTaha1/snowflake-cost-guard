# Snowflake Cost Guard (FinOps Analyzer)

[![CI](https://github.com/ShaikTaha1/snowflake-cost-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/ShaikTaha1/snowflake-cost-guard/actions)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

Zero-dependency **Snowflake & cloud warehouse FinOps analyzer**. Reads exported `QUERY_HISTORY` CSV logs, computes estimated credit burn & dollar spend by warehouse/role, flags expensive SQL and spilling anti-patterns (`SELECT *`, full-table scans, remote disk spilling, `CROSS JOIN`, over-provisioned auto-suspend), and emits a prioritized Markdown + JSON optimization report.

## Workflow

<p align="center">
  <img src="./assets/finops-guard.svg" alt="Snowflake Cost Guard FinOps Workflow" width="100%" />
</p>

```mermaid
flowchart LR
    A["QUERY_HISTORY CSV Export"] --> B["Credit Burn Aggregator\n(warehouse / role)"]
    A --> C["Anti-Pattern Scanner\n(spilling, pruning, SQL)"]
    B --> D["FinOps Report\n(cost_report.md + .json)"]
    C --> D
```

## Architecture Decision & Edge-Case Tests

- **ADR:** [`docs/ADR-001-finops-attribution.md`](docs/ADR-001-finops-attribution.md) — Snowflake credit multipliers, heuristic attribution model, and invoice-reconciliation caveats.
- **Edge-Case Tests:** [`tests/test_edge_cases.py`](tests/test_edge_cases.py) — zero-partition safety and `--max-usd` CI budget exit code (**3/3 tests passing**).
- **Governance:** [`SECURITY.md`](SECURITY.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md)

## Quick Start

```bash
python3 -m cost_guard.cli analyze --history sample_data/query_history.csv --out artifacts --credit-price 3.0
python3 -m unittest discover -s tests -v
```
