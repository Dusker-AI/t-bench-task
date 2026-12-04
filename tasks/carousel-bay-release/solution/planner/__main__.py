import argparse
import json
from pathlib import Path
from .handover import operative_row
from .scans import isolated_pins, receipt_rows
from .search import plan


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    scenario = json.loads((args.scenario / "shift.json").read_text(encoding="utf-8"))
    installation = json.loads(Path(__file__).with_name("installation.json").read_text(encoding="utf-8"))
    routes = {
        name: {lead: board["pins"][pin] for lead, pin in board["leads"].items()}
        for name, board in installation.items()
    }
    blocked = {}
    clearances = {}
    for machine in scenario["carousels"]:
        name = machine["id"]
        leads = installation[name]["leads"]
        blocked[name] = {}
        for window, options in machine["windows"].items():
            if "clearance_card" in options:
                rows = receipt_rows(args.scenario / options["clearance_card"])
                clearances[name, window] = rows[operative_row(options.get("handover", ()))]
            if "isolation_card" in options:
                pins = isolated_pins(args.scenario / options["isolation_card"])
                blocked[name][window] = {lead for lead, pin in leads.items() if pin in pins}
    actions = plan(scenario, routes, blocked)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as stream:
        for action in actions:
            key = action["carousel"], action["window"]
            if action["op"] == "load" and key in clearances:
                action["stamp"] = clearances[key]
            stream.write(json.dumps(action, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
