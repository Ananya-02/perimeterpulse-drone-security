# Feature specification — PerimeterPulse

## Product value

A property owner should not need to watch an entire drone recording to understand whether something unusual happened. PerimeterPulse converts time-stamped observations into a searchable activity history, connects repeat sightings, and surfaces a small number of explainable alerts with links back to their evidence frames.

## Key requirements

1. **Ingest and index observations.** Accept a simulated frame caption together with capture time, tracker ID, property zone, and drone telemetry. Store each observation in a queryable frame index.
2. **Reason across time.** Connect observations sharing a tracker ID. Detect a person lingering around the main gate during night hours and a vehicle entering more than once in the monitoring window.
3. **Make alerts verifiable.** Each alert must include severity, trigger reason, evidence frame IDs, confidence, and a suggested next action. The operator must be able to search and inspect the underlying observations.

## Out of scope for this prototype

- Live drone/RTSP video ingestion and flight-controller integration.
- Real computer-vision detection or re-identification. Frame captions and tracker IDs are simulated.
- Automatic dispatch to law enforcement or autonomous drone movement.
- Production authentication, multi-tenant storage, or long-term data retention.

## Acceptance checks

- A blue Ford F150 is classified consistently across its observations and a repeat-entry alert is raised after two entry events on the same track.
- A person observed at the main gate across at least three night-time frames spanning five minutes raises a critical loitering alert.
- The alert lists all contributing frame IDs.
- A user can search the index by object, zone, or caption text and export matching records.
- A newly ingested simulated frame is added to the index and the complete dataset is analysed again.
