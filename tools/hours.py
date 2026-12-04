"""The saved hours the site's time slider plays back. Standard library only.

  python tools/hours.py index hours
      hours/index.json: every saved hour under hours/ (hours/YYYY/MM/DD/HH.json), oldest first, as "YYYY-MM-DDTHH".
      The Missouri + Illinois job copies each latest.json there in full (216 counties).

  python tools/hours.py slim usa/latest.json usa/hours
      usa/hours/YYYY/MM/DD/HH.json: the hour's USA forecast, keeping only counties at SLIM_MIN or more (about 500 of
      3,089, ~16 KB; the rest read as "under 0.5%"), then usa/hours/index.json as above.

  python tools/hours.py backfill usa/hours
      Rebuild usa/hours from every committed version of usa/latest.json (git history), for hours saved before
      this script existed.

The page reads index.json, then fetches the last saved hours from it, so an hour the job missed is just a gap.
"""
import json
import subprocess
import sys
from pathlib import Path

SLIM_MIN = 0.005


def index(folder):
    folder = Path(folder)
    hours = sorted(f"{p.parent.parent.parent.name}-{p.parent.parent.name}-{p.parent.name}T{p.stem}"
                   for p in folder.glob("*/*/*/*.json"))
    (folder / "index.json").write_text(json.dumps(hours, separators=(",", ":")) + "\n")
    return hours


def slim(latest):
    keep = [[c[0], *(round(v, 4) for v in c[1:4])] for c in latest["counties"] if c[1] >= SLIM_MIN]
    return {k: latest[k] for k in ("decision_hour", "window", "generated_at", "model_trained", "runs_used")
            if k in latest} | {"min": SLIM_MIN, "counties": keep}


def write_slim(latest, folder):
    h = latest["decision_hour"]                                   # 2026-12-04T22:00Z
    path = Path(folder) / h[:4] / h[5:7] / h[8:10] / f"{h[11:13]}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(slim(latest), separators=(",", ":")) + "\n")
    return path


def backfill(folder, source="usa/latest.json"):
    commits = subprocess.run(["git", "log", "--format=%H", "--", source], capture_output=True, text=True,
                             check=True).stdout.split()
    for c in commits:
        text = subprocess.run(["git", "show", f"{c}:{source}"], capture_output=True, text=True).stdout
        if text:
            print(write_slim(json.loads(text), folder))


def main(argv):
    cmd, *args = argv
    if cmd == "index":
        print(f"{len(index(args[0]))} hours in {args[0]}/index.json")
    elif cmd == "slim":
        print(write_slim(json.loads(Path(args[0]).read_text()), args[1]))
        index(args[1])
    elif cmd == "backfill":
        backfill(args[0])
        index(args[0])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
