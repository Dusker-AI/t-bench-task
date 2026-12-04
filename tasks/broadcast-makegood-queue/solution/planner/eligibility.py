"""Resolve final audience outcomes and retain the controlling signed IDs."""

import re


def owes_replacement(note):
    # Preparatory reports can describe the same interruption as an actual
    # switch. Keep the audience path and any actual continuation of it.
    public = []
    for sentence in re.split(r"(?<=[.!?])\s+", note.lower()):
        if "audience return" in sentence:
            public.append(sentence[sentence.index("audience return"):])
        elif public and (
            sentence.startswith(("the operator ", "it stayed ", "it resumed "))
            and not re.search(r"\b(plan|proposed|would|if)\b", sentence)
        ):
            public.append(sentence)
    account = " ".join(public)
    if re.search(r"\b(?:cut|switched) away\b[^.]*\bbefore\b[^.]*\bclos", account):
        return True
    if re.search(r"\b(?:switched onto|joined)\b[^.]*\bafter\b[^.]*\bopen", account):
        return True
    return bool(re.search(
        r"\b(?:dropped|missed|omitted|lost)\b[^.]*\b(?:opening|middle|closing|read)\b"
        r"|\binterrupted\b"
        r"|\b(?:played|carried)\b[^.]*\binstead\b",
        account,
    ))


def eligible_reports(shift, reports):
    controlling = {}
    for report in reports:
        if report["status"] != "signed":
            continue
        incident = report["incident"]
        if incident not in controlling or report["revision"] > controlling[incident]["revision"]:
            controlling[incident] = report
    return {incident: report["id"] for incident, report in controlling.items() if owes_replacement(report["note"])}
