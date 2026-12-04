"""Claim intake: modifiers, receipt times and claim versions (CEP-4.2 section 3)."""
from collections import defaultdict
from datetime import datetime

MODIFIER_POSITIONS = 4  # the CMS-1500 / 837P line has four modifier positions; later ones are not read


def read_modifiers(line):
    """Modifiers as the claim system reads them: trimmed, upper case, positions 1-4 only."""
    return [m.strip().upper() for m in (line.get("modifiers") or [])][:MODIFIER_POSITIONS]


def receipt_time(claim):
    return datetime.fromisoformat(claim["received_at"])


def resolve_versions(batch, history):
    """Return ({claim_id: (source, claim)}, set of active claim ids).

    A family is linked through original_claim_id across both files. Its latest claim by receipt
    time is active unless it is a void. Equal receipt times: the higher claim number wins
    (claim numbers are issued in keying order)."""
    claims = {}
    for c in history:
        claims[c["claim_id"]] = ("H", c)
    for c in batch:
        claims[c["claim_id"]] = ("B", c)
    parent = {cid: cid for cid in claims}

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for cid, (_, c) in claims.items():
        ref = c.get("original_claim_id")
        if ref and ref in claims:
            parent[root(cid)] = root(ref)
    families = defaultdict(list)
    for cid in claims:
        families[root(cid)].append(cid)
    active = set()
    for members in families.values():
        # received_at is ISO 8601, so the text sorts in time order
        latest = max(members, key=lambda cid: (claims[cid][1]["received_at"], cid))
        if claims[latest][1]["frequency_code"] != "8":
            active.add(latest)
    return claims, active
