
import os
import json
import uuid
import hashlib
from datetime import datetime, timezone


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRACE_DIR = os.path.join(BASE_DIR, "traces", "generated")


def save_analysis_trace(email_text, analysis, mode, app_mode):
    """Save a privacy-conscious execution trace."""

    os.makedirs(TRACE_DIR, exist_ok=True)

    run_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()

    email_text = email_text or ""

    input_fingerprint = hashlib.sha256(
        email_text.encode("utf-8")
    ).hexdigest()

    if "Gemini AI" in mode:
        analysis_method = "Gemini AI"
        tool_calls = [
            "analyze_email",
            "Gemini generate_content",
        ]
    else:
        analysis_method = "Rule-based fallback"
        tool_calls = [
            "analyze_email",
            "demo_analysis",
        ]

    trace = {
        "run_id": run_id,
        "timestamp_utc": timestamp,
        "application": "MailMate AI",
        "application_mode": app_mode,
        "input": {
            "type": "email",
            "character_count": len(email_text),
            "sha256_fingerprint": input_fingerprint,
            "email_content_saved": False,
            "privacy_note": "Email body is not stored in execution traces."
        },
        "agent_decision": {
            "analysis_method": analysis_method,
            "priority": analysis.priority,
            "important": analysis.important,
            "category": analysis.category,
            "reason": analysis.reason,
        },
        "tool_calls": tool_calls,
        "tool_results": {
            "analysis_completed": True,
            "tasks_extracted": len(analysis.tasks),
            "deadlines_extracted": len(analysis.deadlines),
            "suggested_reply_generated": bool(analysis.reply_draft),
        },
        "final_status": "success",
    }

    filename = f"analysis_{run_id}.json"
    filepath = os.path.join(TRACE_DIR, filename)

    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(trace, file, indent=4, ensure_ascii=False)

    return trace
