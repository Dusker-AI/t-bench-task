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
        # MUE units (6.2): the units billed on the line
        self.units = int(line["units"])


def build(claims, active):
    """Lines of active claims (history: PAID lines only) and their encounters."""
    lines = []
    for cid, (source, claim) in claims.items():   # file order: history, then batch
        if cid not in active:
            continue
        for ln in claim["lines"]:
            if source == "H" and ln.get("line_status") != "PAID":
                continue
            rendering = claim["rendering_npi"]   # 2.3: the rendering provider named on the claim
            lines.append(Line(source, claim, ln, rendering))
    encounters = defaultdict(list)
    for line in lines:
        encounters[line.encounter].append(line)
    return lines, encounters
