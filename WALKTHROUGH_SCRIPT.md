# 5–8 minute walkthrough — speaking notes

Use these as prompts, not as a script to read word-for-word. Speak naturally and show the live app while explaining it.

## 0:00–0:40 — Context

"I built PerimeterPulse as a small drone-security monitoring console. The goal is to avoid making an operator watch the entire recording. Instead, the system keeps a searchable record of observations and highlights patterns that may need a human to check. For this prototype, the video is represented by frame descriptions and the telemetry is simulated, as allowed in the assignment brief."

## 0:40–1:40 — Architecture and assumptions

"A frame arrives with a timestamp, a caption, a tracker ID, a property zone, and telemetry. The normaliser extracts an object label and a simple action. The tracker ID lets the rule engine connect observations across time. Each frame is written to SQLite, while alerts keep the frame IDs that caused them. I chose a transparent rule engine so I can explain exactly why an alert was raised."

## 1:40–3:10 — Demonstrate the alert reasoning

"The first example is the person near the main gate after midnight. This is not based on one frame. The same track appears in four frames over more than five minutes, within the configured night window. Those four frame IDs are attached to the critical alert. The recommendation is to ask on-site staff to verify the location; the system does not assume intent."

"The second example is the blue Ford F150. The same tracker ID is seen entering twice. The system raises a medium-priority repeat-entry alert and keeps both entry frames as evidence."

## 3:10–4:20 — Search and follow-up questions

"The evidence index can be filtered by object, zone, or caption text. I can inspect an individual frame and see its telemetry. The analyst tab answers a few common questions by retrieving records from that same index. I included the evidence frame IDs so the answer can be checked instead of trusting a free-form response."

## 4:20–5:20 — Live simulation

"I can add a new observation from the simulation lab. The frame gets a timestamp and telemetry, is indexed, and the full dataset is analysed again. In a real system, the frame caption and track ID would be supplied by a vision and tracking pipeline."

## 5:20–6:20 — Testing and limitations

"I wrote tests for object classification, repeated entry, night loitering, restricted-zone activity, and the low-altitude safety threshold. The largest limitation is that captions and IDs are simulated, so this validates the event and alert pipeline, not the accuracy of a real visual model. Next I would connect a detector and tracker, validate thresholds against labelled data, and move persistent storage out of the app process."

## 6:20–7:00 — Your process (about 20%)

"I started by breaking the brief into ingestion, indexing, temporal reasoning, alerts, and the operator interface. I used [name the AI tools you actually used] to help with [specific task]. I reviewed the generated suggestions, tested the rules against edge cases, and adjusted [mention your own change]."

## Before recording

- Open the deployed link in an incognito/private window.
- Reset the demo so the sample scenario is predictable.
- Show the midnight alert, the two vehicle entries, the evidence index, a Q&A example, and one newly ingested frame.
- Keep your report and architecture diagram ready.
- Record in your own voice. The assignment brief says a voiceover is required.
