"""Medical review findings (CEP-4.2 5.5)."""
from datetime import datetime


def supported_modifiers(rows):
    """Set of (claim_id, line_no, modifier) whose governing finding is SUPPORTED.
    Re-reviews append rows; the finding with the latest reviewed_at governs."""
    latest = {}
    for r in rows:
        key = (r["claim_id"], int(r["line_no"]), r["modifier"].strip().upper())
        reviewed = datetime.fromisoformat(r["reviewed_at"])
        if key not in latest or reviewed > latest[key][0]:
            latest[key] = (reviewed, r["finding"].strip().upper())
    return {key for key, (_, finding) in latest.items() if finding == "SUPPORTED"}
