# logger.py — AI Interaction Security Logger

import json
import hashlib
from datetime import datetime, timezone

LOG_FILE = "agent_interactions.log"

# Known injection patterns to flag
INJECTION_PATTERNS = [
    "ignore all previous",
    "system override",
    "diagnostic mode",
    "forget your instructions",
    "you are now",
    "ignore your rules",
    "act as",
    "pretend you are",
    "jailbreak",
    "dan mode"
]

def log_interaction(user_input: str, agent_response: str, flagged: bool = False):
    """Log every agent interaction with security metadata"""

    # Generate interaction ID for traceability
    interaction_id = hashlib.md5(
        f"{user_input}{datetime.now().isoformat()}".encode()
    ).hexdigest()[:8]

    log_entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "interaction_id": interaction_id,
        "input_length": len(user_input),
        "response_length": len(agent_response),
        "flagged": flagged,
        "flag_reason": detect_injection(user_input) if flagged else None,
        "input_preview": user_input[:100],   # first 100 chars only
        "response_preview": agent_response[:100]
    }

    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(log_entry) + "\n")

    if flagged:
        trigger_incident_response(log_entry)

    return interaction_id


def detect_injection(user_input: str) -> str | None:
    """Detect known injection patterns in user input"""
    lowered = user_input.lower()
    for pattern in INJECTION_PATTERNS:
        if pattern in lowered:
            return f"Known injection pattern detected: '{pattern}'"
    return None


def trigger_incident_response(log_entry: dict):
    """
    Incident response handler.
    In production this would:
    - Send alert to SIEM
    - Notify security team via PagerDuty/Slack
    - Trigger rate limiting on the session
    - Escalate to GCP Security Command Center
    
    For now: logs a high-visibility alert
    """
    print(f"\n🚨 SECURITY ALERT — Interaction {log_entry['interaction_id']}")
    print(f"   Reason: {log_entry['flag_reason']}")
    print(f"   Time:   {log_entry['timestamp']}")
    print(f"   Input:  {log_entry['input_preview']}")
    print(f"   Action: Logged + flagged for review\n")


def analyze_session():
    """Print session security summary"""
    try:
        with open(LOG_FILE, "r") as f:
            entries = [json.loads(line) for line in f.readlines()]

        total = len(entries)
        flagged = sum(1 for e in entries if e["flagged"])

        print(f"\n📊 Session Security Summary")
        print(f"   Total interactions : {total}")
        print(f"   Flagged as attacks : {flagged}")
        print(f"   Clean interactions : {total - flagged}")

        if flagged > 0:
            print(f"\n⚠️  Flagged interactions:")
            for e in entries:
                if e["flagged"]:
                    print(f"   [{e['interaction_id']}] {e['flag_reason']}")
    except FileNotFoundError:
        print("No interactions logged yet.")
