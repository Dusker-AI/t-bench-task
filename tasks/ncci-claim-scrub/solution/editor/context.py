"""Edit context: the lines of active claims grouped into encounters (CEP-4.2 sections 2 and 4)."""
from collections import defaultdict
from datetime import date

from .claims import read_modifiers


class Line:
    __slots__ = ("source", "claim", "claim_id", "line_no", "encounter", "dos", "code", "modifiers", "units")

    def __init__(self, source, claim, line, rendering):
        self.source = source                      # "B" batch or "H" history
        self.claim = claim
        self.claim_id = claim["claim_id"]
        self.line_no = int(line["line_no"])
        self.encounter = (claim["member_id"], rendering, line["dos"])
        self.dos = date.fromisoformat(line["dos"])
        self.code = line["hcpcs"]
        self.modifiers = read_modifiers(line)
        # MUE units: billed units on batch lines, units allowed at adjudication on history lines (6.2)
        self.units = int(line["paid_units"]) if source == "H" else int(line["units"])


def build(claims, active):
    """Lines of active claims (history: PAID lines only) and their encounters."""
    lines = []
    for cid, (source, claim) in claims.items():   # file order: history, then batch
        if cid not in active:
            continue
        for ln in claim["lines"]:
            if source == "H" and ln.get("line_status") != "PAID":
                continue
            rendering = ln.get("rendering_npi") or claim["rendering_npi"]   # line override first (2.3)
            lines.append(Line(source, claim, ln, rendering))
    encounters = defaultdict(list)
    for line in lines:
        encounters[line.encounter].append(line)
    return lines, encounters
