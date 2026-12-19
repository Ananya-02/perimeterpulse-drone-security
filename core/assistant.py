"""Grounded question answering and optional LLM summaries."""

from __future__ import annotations

import os
from typing import Any

import requests


def answer_question(question: str, frames: list[dict[str, Any]], alerts: list[dict[str, Any]]) -> str:
    """Answer common investigator questions using the indexed evidence."""
    q = question.lower().strip()
    if not q:
        return "Ask me about a vehicle, person, location, time window, or alert."

    if any(term in q for term in ("what objects", "which objects", "objects were", "object list")):
        labels = sorted({row["object_label"] for row in frames if row.get("object_type") != "unknown"})
        return "Objects observed in this monitoring window: " + ", ".join(labels) + "."

    if any(term in q for term in ("alert", "incident", "risk", "loiter")):
        if not alerts:
            return "No alerts were generated for the current monitoring window."
        lines = [
            f"{a['severity'].upper()}: {a['title']} — {a['message']} Evidence: {', '.join(a['evidence_frame_ids'])}."
            for a in alerts
        ]
        return "Alerts in the current index:\n\n" + "\n\n".join(lines)

    keywords = {
        "truck": ("truck", "f150", "pickup"),
        "vehicle": ("truck", "van", "car", "cart", "vehicle"),
        "person": ("person",),
        "gate": ("gate",),
        "garage": ("garage",),
        "restricted": ("restricted",),
    }
    selected = None
    for key, values in keywords.items():
        if key in q or any(v in q for v in values):
            selected = key
            break

    matches = []
    for row in frames:
        description = row.get("description", "").lower()
        label = row.get("object_label", "").lower()
        zone = row.get("zone", "").lower()
        if selected == "truck" and ("truck" in label or "f150" in label or "truck" in description or "f150" in description):
            matches.append(row)
        elif selected == "vehicle" and row.get("object_type") in keywords["vehicle"]:
            matches.append(row)
        elif selected == "person" and row.get("object_type") == "person":
            matches.append(row)
        elif selected == "gate" and "gate" in zone:
            matches.append(row)
        elif selected == "garage" and "garage" in zone:
            matches.append(row)
        elif selected == "restricted" and "restricted" in zone:
            matches.append(row)

    if matches:
        bullets = [
            f"• {row['timestamp'][0:10]} {row['timestamp'][11:16]} — {row['object_label']} at {row['zone']} "
            f"({row['action']}); frame {row['frame_id']}."
            for row in matches
        ]
        return f"I found {len(matches)} matching indexed frame(s):\n\n" + "\n".join(bullets)

    if "blue" in q or "ford" in q:
        matches = [row for row in frames if "blue ford" in row.get("object_label", "").lower()]
        if matches:
            return (
                f"The Blue Ford F150 appears in {len(matches)} indexed frame(s). "
                f"Its entry observations are "
                f"{sum(row['action'] == 'entry' for row in matches)}; "
                f"see frames {', '.join(row['frame_id'] for row in matches)}."
            )

    return (
        "I could not map that question to a specific indexed field. Try asking "
        "about 'truck events', 'people near the gate', 'restricted-zone activity', "
        "or 'what alerts were raised'."
    )


def generate_ai_summary(
    frames: list[dict[str, Any]], alerts: list[dict[str, Any]],
) -> tuple[str, bool]:
    """Use an optional OpenAI-compatible endpoint; fall back to a grounded summary.

    Set OPENAI_API_KEY and optionally OPENAI_MODEL / OPENAI_BASE_URL. The app
    stays fully usable without credentials.
    """
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if key:
        model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1/chat/completions")
        evidence = {
            "frames": [
                {k: row.get(k) for k in ("frame_id", "timestamp", "description", "zone", "object_label", "action")}
                for row in frames
            ],
            "alerts": [
                {k: row.get(k) for k in ("severity", "title", "message", "evidence_frame_ids")}
                for row in alerts
            ],
        }
        prompt = (
            "Write one concise security-operations summary sentence using only the supplied evidence. "
            "Do not infer identities, motives, or facts not present. Mention the most important alert "
            "and one notable routine pattern if available. Evidence JSON:\n" + str(evidence)
        )
        try:
            response = requests.post(
                base_url,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "You are a cautious drone security analyst. Never invent evidence."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.2,
                },
                timeout=20,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"].strip()
            if content:
                return content, True
        except (requests.RequestException, KeyError, IndexError, ValueError):
            pass

    if not frames:
        return "No frames have been indexed yet; run the simulation or add an observation to begin monitoring.", False
    object_labels = sorted({row["object_label"] for row in frames if row.get("object_type") != "unknown"})
    critical = [alert for alert in alerts if alert["severity"] == "critical"]
    if critical:
        headline = critical[0]["title"].lower()
        return (
            f"Across {len(frames)} indexed frames, the system recorded {', '.join(object_labels[:4])} "
            f"and raised a critical alert for {headline}; review its linked evidence before taking action."
        ), False
    if alerts:
        return (
            f"Across {len(frames)} indexed frames, the system recorded {', '.join(object_labels[:4])} "
            f"and generated {len(alerts)} reviewable alert(s), with evidence retained for each."
        ), False
    return (
        f"Across {len(frames)} indexed frames, the system recorded {', '.join(object_labels[:4])} "
        "and found no activity meeting the configured alert thresholds."
    ), False
