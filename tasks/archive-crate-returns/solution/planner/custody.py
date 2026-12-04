"""Resolve signed revisions and interpret the recorded handovers."""

import json
import re


ACTUAL_FAILURE = re.compile(
    r"\b(?:stayed in the packing cage|packing still had|folder only|and no crates|"
    r"still with packing at cutoff|remained behind at packing|trolley never arrived|"
    r"packing took custody .+? again|"
    r"seal was (?:torn|broken) at the transfer|crossed unsealed|lid open during acceptance|"
    r"no crate changed hands|handover was deferred|no physical transfer occurred|"
    r"no record of the seals|could not confirm where)\b"
)
SCOPE = re.compile(r"\b(?:every|all|whole|entire|complete|full)\b")
TRANSFER = re.compile(r"\b(?:took|transferred|handed|brought|came|gave up|gave|moved|accepted|reached)\b")
SEALED = re.compile(r"\b(?:sealed|unbroken|untouched|intact|without breaking a seal)\b")
CLOSING = re.compile(r"\b(?:close|closing|cutoff|closed)\b")
RETAINED = re.compile(r"\b(?:held|retained|kept|stayed|custody|our rack)\b")
UNEXECUTED = re.compile(r"\b(?:considered|proposal|plan was|fallback plan|planned transfer only)\b")
CRATES = re.compile(r"\b(?:crate\w*|case\w*|batch|carton\w*)\b")
EQUIPMENT = re.compile(r"\b(?:trolley|cart|dolly|folder|papers|checklist|packing material)\b")
BACK_TO_PACKING = re.compile(r"\bback to packing\b")
RETURN_REFERENCE = re.compile(r"\b(first|former|second|latter)\b")
NO_RETURN = re.compile(r"\b(?:no|none|never|did not)\b")


def item_order(clause):
    if "in this order" in clause:
        ordered = clause.split("in this order", 1)[1].split(" and ", 1)
    else:
        ordered = clause.split(", then ", 1)
    if len(ordered) == 2 and any(EQUIPMENT.search(item) for item in ordered):
        return ordered
    return None


def attests(note):
    """Read custody facts in the stated attempt."""
    text = re.sub(r'"[^"]*"|“[^”]*”', "", note.casefold())
    ordered = None
    factual = []
    for clause in re.split(r"[.!;]", text):
        if UNEXECUTED.search(clause):
            continue
        ordered = item_order(clause) or ordered
        returned = BACK_TO_PACKING.search(clause)
        if returned and not NO_RETURN.search(clause[:returned.start()]):
            subject = clause
            reference = RETURN_REFERENCE.search(clause)
            if reference and ordered:
                subject = ordered[int(reference[1] in {"second", "latter"})]
            if EQUIPMENT.search(subject) and not CRATES.search(subject):
                continue
            return False
        factual.append(clause)
    account = " ".join(factual)
    if ACTUAL_FAILURE.search(account):
        return False
    return all(test.search(account) for test in (SCOPE, TRANSFER, SEALED, CLOSING, RETAINED))


def read_ledger(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def select_latest(records, allowed_statuses=("signed",)):
    latest = {}
    for record in records:
        if record["status"] not in allowed_statuses:
            continue
        key = record["batch"], record["attempt"]
        previous = latest.get(key)
        if previous is None or record["revision"] > previous["revision"]:
            latest[key] = record
    return latest


def resolve(batches, ledgers, reader=attests):
    packing, receiving = (select_latest(rows) for rows in ledgers)
    approvals = {}
    for batch in batches:
        for attempt in reversed(batch["attempts"]):
            key = batch["id"], attempt
            left, right = packing.get(key), receiving.get(key)
            if left and right and reader(left["note"]) and reader(right["note"]):
                approvals[batch["id"]] = sorted((left["id"], right["id"]))
                break
    return approvals
