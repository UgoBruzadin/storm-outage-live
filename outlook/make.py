"""The outage outlook: one image of the counties on alert this hour (usa/outlook.svg), to share or embed.

Run by the USA hourly job after the forecast and the alerts. Standard library only. Draws each county at the alert
level its chance reaches (alerts/config.json, the levels of the model that made the forecast), over gray states,
with the forecast window, a legend and the disclaimer. Counties whose outage record is unreliable (outlook_shapes.json
"unreliable", from storm-outage-risk scripts/make_usa_site.py) are drawn as no alert, as they get none.

Usage: python outlook/make.py [--latest usa/latest.json] [--out usa/outlook.svg]
"""
import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COLORS = ["#f2925f", "#9c3c16"]            # Elevated, High (the site's ramp)
IDLE, STATE, BG, INK, MUTED = "#e4e3dc", "#ffffff", "#fcfcfb", "#0b0b0b", "#6b6a66"


def hour(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)


def window(forecast, tz="America/Chicago"):
    a, b = (hour(t).astimezone(ZoneInfo(tz)) for t in forecast["window"])
    f = lambda t: f"{t:%I %p}".lstrip("0").lower()   # noqa: E731
    return f"{a:%a %b} {a.day}, {f(a)} to {f(b)} {b:%Z}"


def svg(forecast, levels, shapes):
    w, h = shapes["width"], shapes["height"]
    top, foot = 64, 54
    skip = set(shapes.get("unreliable", []))
    level = {}
    for region, chance, *_ in forecast["counties"]:
        if region in skip:
            continue
        reached = [i for i, lv in enumerate(levels) if chance >= lv["chance"]]
        if reached:
            level[region] = reached[-1]
    n = [sum(1 for v in level.values() if v == i) for i in range(len(levels))]
    paths = [f'<path d="{d}" fill="{COLORS[level[r]] if r in level else IDLE}"/>'
             for r, d in shapes["counties"].items()]
    states = "".join(f'<path d="{d}"/>' for d in shapes["states"])
    legend, x = [], 20
    for i, lv in enumerate(levels):
        label = f"{lv['label']}: {lv['chance']:.0%}+ ({n[i]})"
        legend.append(f'<rect x="{x}" y="{top + h + 14}" width="14" height="14" rx="3" fill="{COLORS[i]}"/>'
                      f'<text x="{x + 20}" y="{top + h + 26}">{escape(label)}</text>')
        x += 30 + 8 * len(label)
    total = sum(n)
    title = f"{total} {'county' if total == 1 else 'counties'} on outage alert" if total else "No counties on outage alert"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h + top + foot}" width="{w}" height="{h + top + foot}" '
        f'font-family="system-ui, -apple-system, Segoe UI, sans-serif">'
        f'<rect width="100%" height="100%" fill="{BG}"/>'
        f'<text x="20" y="32" font-size="22" font-weight="700" fill="{INK}">{escape(title)}</text>'
        f'<text x="20" y="54" font-size="14" fill="{MUTED}">New outages {escape(window(forecast))} · made '
        f'{escape(forecast["decision_hour"].replace("T", " ").replace(":00Z", ":00 UTC"))}</text>'
        f'<g transform="translate(0,{top})" stroke="{BG}" stroke-width=".3">{"".join(paths)}</g>'
        f'<g transform="translate(0,{top})" fill="none" stroke="{STATE}" stroke-width="1">{states}</g>'
        f'<g font-size="13" fill="{INK}">{"".join(legend)}</g>'
        f'<text x="{w - 20}" y="{top + h + 26}" font-size="11" fill="{MUTED}" text-anchor="end">Experimental research '
        f'forecast · not from your utility or the NWS · storm-outage-risk</text>'
        f'</svg>\n')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--latest", default=ROOT / "usa" / "latest.json", type=Path)
    ap.add_argument("--out", default=ROOT / "usa" / "outlook.svg", type=Path)
    ap.add_argument("--shapes", default=HERE / "outlook_shapes.json", type=Path)
    a = ap.parse_args(argv)
    forecast = json.loads(a.latest.read_text())
    cfg = json.loads((ROOT / "alerts" / "config.json").read_text())
    levels = cfg["levels"].get(forecast.get("model_trained"))
    if not levels:
        print(f"No alert levels for the model trained {forecast.get('model_trained')}: no outlook drawn.")
        return 0
    levels = sorted(levels, key=lambda lv: lv["chance"])
    a.out.write_text(svg(forecast, levels, json.loads(a.shapes.read_text())))
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
