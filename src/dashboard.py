#!/usr/bin/env python3
"""Generate a self-contained static dashboard.html from Sentinel memos.

No API key in the frontend: this renders memo JSON produced by
sentinel.py (mock by default, or --input memos.json from a live run).
Unknown fields render as "unknown", never 0.
Data: CoinGecko API. Scores computed by LongTail Sentinel, not CoinGecko.
"""
import argparse, html, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sentinel import run  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COLORS = {"WATCH": "#1a7f37", "MONITOR": "#bf8700", "AVOID": "#cf222e"}


def fmt(v, metric=""):
    if v == "unknown":
        return "unknown"
    if v is None:
        return "none (renounced)" if metric.endswith("_authority") else "unknown"
    if isinstance(v, float):
        return f"{v:,.2f}"
    if isinstance(v, int):
        return f"{v:,}"
    return str(v)


def card(m):
    c = COLORS.get(m["verdict"], "#555")
    rows = "".join(
        f"<tr><td>{html.escape(e['metric'])}</td><td>{html.escape(fmt(e['value'], e['metric']))}</td>"
        f"<td class='src'>{html.escape(e['source'])}</td></tr>"
        for e in m["evidence"])
    reasons = "".join(f"<li>{html.escape(r)}</li>" for r in m["reasons"])
    return f"""<section class="card">
<h2>{html.escape(str(m['token']))}
<span class="badge" style="background:{c}">{html.escape(m['verdict'])} · {m['score']}/100</span></h2>
<p class="pool">Pool: {html.escape(str(m['pool']))}</p>
<table><tr><th>Metric</th><th>Value</th><th>Source</th></tr>{rows}</table>
<ul>{reasons}</ul></section>"""


def render(memos, mock=True):
    label = "Mock data (bundled fixtures) — run sentinel.py --live for real pools." if mock \
        else "Live memo file rendered statically; no key in this page."
    cards = "\n".join(card(m) for m in memos)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>LongTail Sentinel — Solana new-pool risk memos</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem;background:#0d1117;color:#e6edf3}}
.card{{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:1rem 1.5rem;margin:1rem 0}}
.badge{{color:#fff;border-radius:999px;padding:.15rem .7rem;font-size:.85rem;vertical-align:middle}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #30363d;padding:.35rem .6rem;text-align:left}}
.src{{color:#8b949e;font-size:.85rem}}.pool{{color:#8b949e;word-break:break-all}}
</style></head><body>
<h1>LongTail Sentinel</h1>
<p>Deterministic risk memos for fresh Solana pools. Every number cites its
source endpoint; unknown fields stay unknown and earn no score points.</p>
<p><strong>{html.escape(label)}</strong></p>
{cards}
<footer><p>Score/verdict computed by LongTail Sentinel, not CoinGecko.
Data: CoinGecko API.</p></footer>
</body></html>
"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="memo JSON file (default: mock memos)")
    ap.add_argument("--out", default=str(ROOT / "dashboard.html"))
    a = ap.parse_args()
    if a.input:
        memos, mock = json.loads(Path(a.input).read_text()), False
    else:
        memos, mock = run(live=False, log=False), True
    Path(a.out).write_text(render(memos, mock))
    print(f"wrote {a.out} ({len(memos)} memos, mock={mock})")
