"""Runs one cycle: versions, context, PTP, MUE, add-on, decisions (CEP-4.2 section 8)."""
from . import context, edits
from .claims import resolve_versions
from .io import load
from .review import supported_modifiers


def run(data_dir):
    data = load(data_dir)
    claims, active = resolve_versions(data["batch"], data["history"])
    lines, encounters = context.build(claims, active)
    supported = supported_modifiers(data["reviews"])
    denied = {}
    edits.apply_ptp(lines, encounters, data["ptp"], supported, data["x_codes"], denied)
    edits.apply_mue(lines, data["mue"], denied)
    edits.apply_addon(lines, encounters, data["addon"], denied)
    batch_lines = {(l.claim_id, l.line_no): l for l in lines if l.source == "B"}
    rows = []
    for claim in data["batch"]:
        for ln in claim["lines"]:
            no = int(ln["line_no"])
            if claim["claim_id"] not in active:
                rows.append((claim["claim_id"], no, "NONE", ""))
                continue
            code = denied.get(id(batch_lines[(claim["claim_id"], no)]), "")
            rows.append((claim["claim_id"], no, "DENY" if code else "ALLOW", code))
    return sorted(rows)
