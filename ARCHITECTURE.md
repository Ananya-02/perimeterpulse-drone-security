# Architecture — PerimeterPulse

## Data flow

```mermaid
flowchart TD
    A[Simulated frame captions] --> C[Ingestion and validation]
    B[Simulated drone telemetry] --> C
    C --> D[Frame normaliser]
    D --> E[Track-aware observation store]
    E --> F[Explainable rule engine]
    F --> G[Alert records + evidence frame IDs]
    E --> H[SQLite frame index]
    G --> H
    H --> I[Operations dashboard]
    H --> J[Evidence search and CSV export]
    H --> K[Grounded analyst Q&A]
```

## Components

| Component | Responsibility | Prototype choice |
|---|---|---|
| Ingestion | Receive a caption, timestamp, track ID, zone, and telemetry | Streamlit form + synthetic seed data |
| Normaliser | Convert caption text into object type, label, and action | Small transparent regex rules |
| Track context | Link sightings of the same tracked entity | `track_id` supplied by the synthetic tracker |
| Alert engine | Evaluate temporal and telemetry rules | Python functions with explicit thresholds |
| Frame index | Persist a row per observed frame and query it | SQLite with timestamp/object/zone indexes |
| Analyst UI | Show alerts, evidence, filters, summary and Q&A | Streamlit + Plotly |
| Optional language model | Condense supplied evidence into a one-sentence summary | OpenAI-compatible Chat Completions endpoint; local fallback |

## Main reasoning rules

- **Night loitering:** same person track, main gate, time between 22:00 and 05:00, at least three observations, and at least five minutes between first and last evidence.
- **Repeated vehicle entry:** same vehicle track with at least two observations classified as `entry`.
- **Restricted-zone activity:** a classified object is observed in a zone whose name includes `restricted`, `service lane`, or `no-entry`.
- **Low-altitude safety:** drone telemetry reports altitude below 5 metres.

The exact thresholds are prototype assumptions, not validated security policy. They should be configurable and calibrated against labelled property data before operational use.

## Data model

**Frame** — `frame_id`, `timestamp`, `description`, `track_id`, `zone`, latitude, longitude, altitude, speed, heading, source, extracted object type/label/action, confidence, and original JSON.

**Alert** — `alert_id`, rule type, severity, title, message, first/last seen time, evidence frame IDs, evidence count, confidence, recommendation, and original JSON.

## Scalability path

For a real deployment, keep the same event contract but replace the synthetic input with a stream consumer. A video pipeline would sample frames, run object detection, track identities across frames, and optionally generate image captions. Telemetry and detections should be time-aligned before being sent to an event processor. Replace local SQLite with PostgreSQL/TimescaleDB for indexed metadata and object storage for clips or frame crops. Use a queue (for example, Kafka or a managed message broker) to decouple ingestion from analysis; partition by property/drone ID; make frame and alert writes idempotent; and use a separate notification service for escalations. Preserve evidence IDs and model/rule versions for auditability.

## Limitations and safeguards

- Captions can be incomplete or wrong; the rule engine only reasons over the supplied synthetic descriptions.
- A track ID is not a verified real-world identity. It is a short-lived object track in this prototype.
- A loitering alert is a prompt for human review, not proof of malicious intent.
- The optional language model is constrained to supplied evidence and should never issue autonomous actions.
- All data is synthetic. Production use requires privacy controls, access logs, retention limits, safety review, and human verification.
