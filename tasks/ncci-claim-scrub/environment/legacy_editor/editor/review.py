"""Medical review findings (CEP-4.2 5.5)."""
from datetime import datetime


def supported_modifiers(rows):
    """Set of (claim_id, line_no, modifier) whose finding is SUPPORTED.
    Medical review reviews each line and modifier once; the export lists findings in review order."""
    latest = {}
    for r in rows:
        key = (r["claim_id"], int(r["line_no"]), r["modifier"].strip().upper())
        reviewed = datetime.fromisoformat(r["reviewed_at"])
        if key not in latest:
            latest[key] = (reviewed, r["finding"].strip().upper())
    return {key for key, (_, finding) in latest.items() if finding == "SUPPORTED"}
