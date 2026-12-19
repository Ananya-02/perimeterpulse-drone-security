# PerimeterPulse — Drone Security Analyst

**Candidate:** [Your name]  
**Date:** [Submission date]  
**Deployed app:** [Paste your public Streamlit URL]

> Replace every bracketed prompt with your own implementation notes and observations. Do not submit a report containing claims you did not verify yourself.

## 1. Problem and feature value

[Explain in your own words why a property owner needs a searchable activity history and timely, evidence-backed alerts.]

## 2. Requirements and assumptions

- Inputs: synthetic timestamped frame captions and drone telemetry.
- Identity continuity: synthetic `track_id` values stand in for object tracking.
- Monitoring window: [state the period used in your final demo].
- Alert thresholds: [state the thresholds you used and why].
- Important limitation: this prototype does not perform real video detection.

## 3. Architecture and design choices

[Insert the architecture from ARCHITECTURE.md or redraw it. Explain the ingestion, normalisation, temporal reasoning, SQLite indexing, and dashboard path.]

## 4. Implementation

[Describe the role of `engine.py`, `storage.py`, `assistant.py`, and `app.py`. Explain how one frame becomes an indexed observation and how an alert keeps its evidence IDs.]

## 5. Experiments and testing

| Test | Input | Expected result | Observed result |
|---|---|---|---|
| Vehicle repeat entry | Same vehicle track enters twice | Medium repeat-entry alert | [Fill after running] |
| Night loitering | Same person at gate in 4 frames over 9.5 minutes | Critical loitering alert | [Fill after running] |
| Restricted area | Cart appears in restricted service lane | High restricted-zone alert | [Fill after running] |
| Low altitude | Add frame with altitude below 5 m | High safety alert | [Fill after running] |
| One vehicle entry | Same vehicle track enters only once | No repeat-entry alert | [Add and run this test] |

Include the actual command and output from `python -m pytest -q`.

## 6. Results and what I observed

[Include screenshots and explain at least two concrete outputs. Mention the frame IDs that support each event. Explain why the midnight gate alert is raised and why the Ford F150 repeat-entry rule is raised.]

## 7. AI tools and my contribution

[Accurately name the AI tools you personally used. For each tool, describe the specific task (for example, brainstorming the rule structure, reviewing edge cases, or generating an initial test), what you inspected, and what you changed. Do not claim a tool was used unless you used it.]

## 8. Limitations and next steps

[Discuss synthetic captions, simulated tracker IDs, rule thresholds, false positives/false negatives, real video ingestion, object tracking, persistent storage, privacy and human review. Prioritise the next two engineering steps.]
