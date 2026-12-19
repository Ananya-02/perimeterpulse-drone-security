# PerimeterPulse — Drone Security Analyst

A small, explainable prototype for turning simulated drone frame captions and telemetry into searchable observations and multi-frame security alerts.

> **Prototype boundary:** The included feed is synthetic. Captions stand in for video-frame descriptions and `track_id` stands in for the output of an object tracker. This is not a live drone integration or a production security system.

## What is included

- **Operations dashboard:** counts, activity-by-zone chart, object mix, alert queue, and a one-sentence monitoring summary.
- **Frame-by-frame index:** SQLite tables for frames and alerts, timestamp/object/zone/text filtering, and CSV export.
- **Cross-frame reasoning:** links observations by tracker ID and checks dwell time, repeat vehicle entry, restricted-zone activity, and low drone altitude.
- **Evidence-first investigation:** every generated alert contains the exact frame IDs used by its rule.
- **Analyst Q&A:** retrieves matching indexed frames for common follow-up questions.
- **Simulation lab:** add a timestamped frame caption and telemetry reading; the complete dataset is re-analysed after ingestion.
- **Tests:** unit tests for the main alert and classification behaviours.
- **Optional LLM summary:** set an OpenAI-compatible API key and model to enable a model-written summary. The app remains usable without an API key.

## Run locally in VS Code (Windows)

1. Install Python 3.11 or 3.12 and VS Code. In VS Code, open this `perimeterpulse` folder.
2. Open **Terminal → New Terminal** and run:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   streamlit run app.py
   ```

3. Open the local URL printed in the terminal (usually `http://localhost:8501`).
4. Try the four tabs. In **Simulation lab**, add an observation that uses the same `track_id` as an existing track to demonstrate cross-frame reasoning.

If PowerShell blocks activation, run this once in the current terminal and then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Run tests

```powershell
python -m pytest -q
```

Expected result: all tests pass.

## Optional LLM summary

The dashboard generates a deterministic, evidence-based local summary by default. To enable a model-written summary, set environment variables before starting Streamlit:

```powershell
$env:OPENAI_API_KEY="your_key"
$env:OPENAI_MODEL="your_available_model_id"
# Optional for an OpenAI-compatible provider:
$env:OPENAI_BASE_URL="https://api.openai.com/v1/chat/completions"
streamlit run app.py
```

Use a model ID that is enabled for your account. Do not commit an API key. If the endpoint is unavailable or returns an error, the app falls back to the local summary.

For Streamlit Community Cloud, add the same values in the app's **Advanced settings → Secrets**. Example:

```toml
OPENAI_API_KEY = "your_key"
OPENAI_MODEL = "your_available_model_id"
OPENAI_BASE_URL = "https://api.openai.com/v1/chat/completions"
```

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository and push this project folder to it. Keep `.streamlit/secrets.toml`, `.env`, `.venv`, and any API keys out of Git.
2. Sign in at [share.streamlit.io](https://share.streamlit.io/) with GitHub.
3. Choose **Create app**, select your repository and branch, and set the app file to `app.py`.
4. Deploy. Community Cloud installs packages from `requirements.txt`.
5. Open the public `*.streamlit.app` URL in a private/incognito browser window to verify that it is accessible without your account.
6. Keep the app deployed while the assignment is being reviewed.

Official instructions: [Deploy an app](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app), [file organisation](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization), and [secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).

### Important note about storage

The app creates a temporary, session-scoped SQLite database and rebuilds its rows from that session's in-memory observations whenever it reruns. It is designed for a small synthetic demo, not durable multi-user operations. Session data can disappear when a session or app process is restarted. A production deployment should use managed PostgreSQL/object storage, authenticated users, access controls, retention policies, and a proper event-ingestion service. Do not enter real property or personal data into this public demo.

## Project structure

```text
perimeterpulse/
├── app.py                    # Streamlit dashboard and interaction flow
├── core/
│   ├── assistant.py           # Evidence-grounded Q&A and optional LLM summary
│   ├── engine.py              # Caption parsing and cross-frame alert rules
│   ├── sample_data.py         # Synthetic frame + telemetry scenario
│   └── storage.py             # SQLite schema, indexing and search
├── tests/
│   └── test_engine.py         # Behaviour tests
├── .streamlit/
│   └── config.toml            # Theme and server settings
├── FEATURE_SPEC.md
├── ARCHITECTURE.md
├── REPORT_STARTER.md
├── WALKTHROUGH_SCRIPT.md
└── requirements.txt
```

## What to customise before submitting

- Change the property zones, sample descriptions, times, and track IDs to reflect a scenario you can explain naturally.
- Change at least one rule threshold and rerun the tests. Record why you selected it and what changed.
- Add one test of your own (for example, a vehicle with only one entry should not trigger the repeat-entry alert).
- Run the deployed app yourself and verify every tab before recording.
- Write the final report in your own words and accurately describe which AI tools you used and what you changed after reviewing their output.
