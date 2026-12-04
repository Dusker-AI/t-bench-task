"""Apply the release desk's operative choices in sequence."""

import re


FINAL_RUN = re.compile(r"\b(?:on the (?:repeat|rerun|final run)|this shift|today)\b")
FULL_TURN = re.compile(
    r"\b(?:one (?:full|complete) (?:turn|rotation|revolution)|(?:all )?six detents|"
    r"came[^.!;]*back to the start mark|made it all the way around)\b"
)
SEATED = re.compile(
    r"\b(?:tote (?:stayed|remained) (?:seated|in its seat)|tote (?:was )?seated throughout|"
    r"tote never (?:lifted|came) out of its seat|tote in place throughout)\b"
)
FAULT = re.compile(
    r"\b(?:caught the tote|catch the tote|tote (?:came loose|fell|left its seat)|"
    r"stopped (?:there|short|early)|ended (?:one|\d+) detents? short|lost motion)\b"
)


def trial_qualified(text):
    report = FINAL_RUN.split(text.casefold())[-1]
    actual = " ".join(
        clause for clause in re.split(r"[.!;]|\binstead\b", report)
        if not re.search(r"\b(?:planned to|proposal|would|intended to|will resume)\b", clause)
    )
    return bool(FULL_TURN.search(actual) and SEATED.search(actual) and not FAULT.search(actual))


def operative_row(entries, qualifies=trial_qualified):
    row = "filled"
    proposals = {}
    for item in sorted(entries, key=lambda entry: entry["seq"]):
        if item["source"] == "bench":
            proposals[item["seq"]] = item
        if item["source"] != "release":
            continue
        directive = item.get("directive")
        if directive in ("filled", "hollow"):
            row = directive
        elif directive == "switch":
            row = "hollow" if row == "filled" else "filled"
        elif directive == "ratify":
            proposal = proposals.get(item.get("reference"), {})
            if "trial_row" in proposal:
                if qualifies(proposal["note"]):
                    row = proposal["trial_row"]
            else:
                row = proposal.get("proposed_row", row)
    return row
