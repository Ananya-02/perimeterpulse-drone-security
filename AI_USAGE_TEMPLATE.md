# AI-tool usage notes (complete truthfully)

The assignment asks you to explain how AI tools helped and what you did with their output. Use this as a checklist; keep only statements that match what you actually did.

## Work supported by AI in this starter implementation

- Breaking the brief into ingestion, frame indexing, temporal reasoning, alerting, UI, testing, and deployment tasks.
- Drafting a first-pass Python rule engine for caption classification and time-based alert rules.
- Drafting unit-test cases for repeat entry, night loitering, restricted-zone activity, and low-altitude telemetry.
- Drafting the README, feature spec, architecture notes, and walkthrough outline.

## Your review and ownership notes — fill these in

- One design choice I kept, and why:
  - [Write your reason.]
- One generated suggestion I changed or rejected:
  - [Describe the actual change; do not invent one.]
- One edge case I tested myself:
  - [Describe the input and observed result.]
- One limitation I found while testing:
  - [Be specific.]
- AI tools and models I actually used:
  - [Exact tool/model names, or say none beyond the assistant used in this conversation.]

## Useful review prompts you can run in your own workflow

1. "Review `core/engine.py` for false positives and false negatives. Give me concrete edge cases; do not rewrite the file yet."
2. "Add a test proving that one vehicle entry does not create a repeat-entry alert. Explain why the test is valid."
3. "Trace one sample person observation from ingestion through SQLite indexing to the final loitering alert. Identify each field used."
4. "Suggest how to replace the synthetic `track_id` with an object tracker output while preserving the frame and alert schema."

Record the prompts you actually run and the changes you make. The walkthrough should describe your real process, not a rehearsed story.
