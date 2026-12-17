# Automated data quality and publication gate

## Timestamp review

Open [Timestamp review](http://127.0.0.1:8770/?page=analysis) after starting the portal below.
Independent 24-hour freshness scenario at 12:00 UTC on 15 December 2026. This diagnostic does not change publication rules. The chart summarizes the snapshot; filters narrow the table and CSV export.
Run `python3 -m unittest test_decisions test_key_audit` for regression checks.

## Investigate record quality

Run `python3 portal.py` and open [Key audit](http://127.0.0.1:8770/?page=audit).
The audit checks **delivery + event_id** in the deliveries snapshot, not the entire upstream history.
Open **Replay lab** to compare a retry, a conflicting update and an incomplete key without changing source data.
Run `python3 -m unittest test_key_audit` to verify the rules.

```mermaid
flowchart LR
    A[deliveries snapshot] --> B{Complete key?}
    B -->|No| C[Missing key]
    B -->|Yes| D{Seen before?}
    D -->|No| E[Keep reference]
    D -->|Yes| F[Compare fields]
    F --> G[Replay or conflict]
```

## Interactive analytics application

Launch the full multi-page workspace with `python3 portal.py`, then open http://127.0.0.1:8770. See [PORTAL.md](PORTAL.md) for setup, data sources, and controls.

Independent AI-assisted portfolio project: a reporting dataset is published only after schema, identity, timestamp, freshness and amount validations pass. Failed batches produce an audit but never replace the last known good snapshot.

```mermaid
flowchart LR
 A[Scheduled CSV delivery] --> B[Immutable input copy]
 B --> C[Quality gate]
 C -->|Pass| D[Content-addressed snapshot]
 D --> E[Latest manifest]
 C -->|Fail| F[Audit and failed task]
 C --> G[Audit JSON]
```

## Run locally
Python 3.10+ with no external dependencies.
```bash
python quality.py
python quality.py --input bad.csv
python -m unittest -v
```
The second CLI command intentionally exits nonzero. The good sample passes three rows. The bad sample triggers duplicate identity, invalid amount, empty key, invalid timestamp and stale delivery findings. A previous successful manifest is unchanged. Every run records an audit keyed by payload and as-of time.

## Airflow orchestration
The provided DAG targets Apache Airflow 2.8–2.10 and runs daily, with retries for transient task failures and no catch-up. Install Airflow using the constraints appropriate to your Python and Airflow versions; mount this repository on scheduler and workers. Add the DAG under the configured DAG folder and set QUALITY_PROJECT_DIR, QUALITY_INPUT_CSV and QUALITY_OUTPUT_DIR in the worker environment. Use a shared durable filesystem and update the input per data interval. The DAG uses the interval end as the freshness clock, fails the task for data issues, and returns a small summary through XCom. Local core has been tested; the Airflow deployment has not been executed.

## Design considerations
A local atomic rename avoids readers observing incomplete files, but this is not a distributed transactional system. Freshness is measured by the latest valid event, not every event. Production improvements include per-source checks, volume drift, row-level lineage, secrets management, alert routing, retries with backoff, schema evolution and distributed storage. Demonstration data is synthetic; do not present it as employer data.
