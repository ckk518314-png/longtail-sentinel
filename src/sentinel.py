#!/usr/bin/env python3
"""LongTail Sentinel — Solana new-pool screening prototype (CLI, one-shot).

Mock mode (default) runs with bundled sample data:
screen -> score -> grounded memo -> optional decision log.
No scheduler, dashboard, wallet check, or outcome-ledger re-check is
implemented yet; those are planned, not current behaviour.
Live mode reads COINGECKO_API_KEY from the environment only and calls the
CoinGecko Pro API (Analyst plan). The key is never printed or stored.
Scores/labels are computed by this project, not CoinGecko fields.
Data: CoinGecko API (attribution required wherever shown).
"""
import argparse, json, os, sys, urllib.request, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://pro-api.coingecko.com/api/v3"

MOCK_POOLS = [
    {"pool": "MockPoolA1111111111111111111111111111111111", "token": "ALPHA",
     "token_address": "MockTokenA111111111111111111111111111111111",
     "liquidity_usd": 182000, "volume_24h_usd": 94000, "age_hours": 9.5,
     "gt_score": 78, "mint_authority": None, "freeze_authority": None,
     "top10_holder_pct": 24.0, "price_change_24h_pct": 18.2},
    {"pool": "MockPoolB2222222222222222222222222222222222", "token": "BRAVO",
     "token_address": "MockTokenB222222222222222222222222222222222",
     "liquidity_usd": 21000, "volume_24h_usd": 260000, "age_hours": 1.2,
     "gt_score": 41, "mint_authority": "MockMintAuth222", "freeze_authority": None,
     "top10_holder_pct": 63.0, "price_change_24h_pct": 412.0},
    {"pool": "MockPoolC3333333333333333333333333333333333", "token": "CHARLIE",
     "token_address": "MockTokenC333333333333333333333333333333333",
     "liquidity_usd": 640000, "volume_24h_usd": 150000, "age_hours": 72.0,
     "gt_score": 88, "mint_authority": None, "freeze_authority": None,
     "top10_holder_pct": 15.0, "price_change_24h_pct": -4.1},
]

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def score(p):
    """Deterministic risk score 0-100 (ours, not a CoinGecko field).

    Unknown live fields are None/"unknown" and earn no points either way:
    verified 2026-12-11 that fresh pools often return gt_score=null and
    empty top_holders, so defaulting them to 0 would fabricate evidence.
    """
    s, reasons = 50, []
    if p["liquidity_usd"] >= 100_000: s += 15; reasons.append("liquidity >= $100k")
    elif p["liquidity_usd"] < 30_000: s -= 20; reasons.append("thin liquidity < $30k")
    for field, pts, label in (("mint_authority", 25, "mint"), ("freeze_authority", 15, "freeze")):
        v = p.get(field)
        if v == "unknown": reasons.append(f"{label} authority unknown (not scored)")
        elif v: s -= pts; reasons.append(f"{label} authority still live")
    top10 = p.get("top10_holder_pct")
    if top10 is None: reasons.append("top-10 holder % unknown (not scored)")
    elif top10 > 50: s -= 20; reasons.append("top-10 holders > 50%")
    elif top10 < 30 and p.get("top10_complete", True):
        s += 10; reasons.append("holder spread ok (<30% top-10)")
    gt = p.get("gt_score")
    if gt is None: reasons.append("GT Score unknown/null (not scored)")
    elif gt >= 70: s += 10; reasons.append("GT Score >= 70")
    elif gt < 50: s -= 10; reasons.append("GT Score < 50")
    age = p.get("age_hours")
    if age is not None and age < 3: s -= 10; reasons.append("pool younger than 3h")
    s = max(0, min(100, s))
    verdict = "WATCH" if s >= 65 else ("AVOID" if s < 40 else "MONITOR")
    return s, verdict, reasons

def memo(p, s, verdict, reasons, source):
    sources = p.get("_sources") or {}
    def ev(metric, value):
        return {"metric": metric, "value": value, "source": sources.get(metric, source)}
    return {
        "token": p["token"], "pool": p["pool"], "verdict": verdict, "score": s,
        "evidence": [
            ev("liquidity_usd", p["liquidity_usd"]),
            ev("volume_24h_usd", p["volume_24h_usd"]),
            ev("age_hours", p.get("age_hours")),
            ev("gt_score", p.get("gt_score")),
            ev("top10_holder_pct", p.get("top10_holder_pct")),
            ev("mint_authority", p.get("mint_authority")),
            ev("freeze_authority", p.get("freeze_authority")),
        ],
        "reasons": reasons,
        "note": "Score/verdict computed by LongTail Sentinel, not CoinGecko. Data: CoinGecko API.",
        "ts": now(),
    }

def cg_get(path, params=None):
    key = os.environ.get("COINGECKO_API_KEY", "")
    if not key:
        raise SystemExit("COINGECKO_API_KEY not set (env only; never commit it)")
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"x-cg-pro-api-key": key, "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def _authority(v):
    """Live token/info returns "no" when authority is renounced (verified
    2026-12-11, 5/5 sampled); missing field means unknown, not safe."""
    if v is None: return "unknown"
    if isinstance(v, str) and v.lower() in ("no", "none", ""): return None
    return v

def _age_hours(created):
    if not created: return None
    try:
        dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
        return round((datetime.now(timezone.utc) - dt).total_seconds() / 3600, 2)
    except ValueError:
        return None

def map_pool(item):
    """Map one live new_pools item; enrichment fields start unknown."""
    a = item.get("attributes") or {}
    rel = item.get("relationships") or {}
    bt = ((rel.get("base_token") or {}).get("data") or {}).get("id", "")
    src = "CoinGecko API /onchain/networks/solana/new_pools"
    return {
        "pool": item.get("id", ""), "token": a.get("name", "?"),
        "token_address": bt.split("_", 1)[1] if "_" in bt else "",
        "liquidity_usd": float(a.get("reserve_in_usd") or 0),
        "volume_24h_usd": float((a.get("volume_usd") or {}).get("h24") or 0),
        "age_hours": _age_hours(a.get("pool_created_at")),
        "gt_score": None, "mint_authority": "unknown",
        "freeze_authority": "unknown", "top10_holder_pct": None,
        "top10_complete": False,
        "price_change_24h_pct": float((a.get("price_change_percentage") or {}).get("h24") or 0),
        "_sources": {"liquidity_usd": src, "volume_24h_usd": src, "age_hours": src},
    }

def enrich(p):
    """Fill gt_score/authorities/top-10 from token endpoints; any failure
    leaves the field unknown rather than inventing a value."""
    addr = p.get("token_address")
    if not addr: return p
    info_src = "CoinGecko API /onchain/networks/solana/tokens/{address}/info"
    try:
        a = (cg_get(f"/onchain/networks/solana/tokens/{addr}/info").get("data") or {}).get("attributes") or {}
        p["gt_score"] = a.get("gt_score")
        p["mint_authority"] = _authority(a.get("mint_authority"))
        p["freeze_authority"] = _authority(a.get("freeze_authority"))
        for m in ("gt_score", "mint_authority", "freeze_authority"):
            p["_sources"][m] = info_src
    except Exception:
        pass
    try:
        holders = cg_get(f"/onchain/networks/solana/tokens/{addr}/top_holders").get("data") or []
        if holders:
            pcts = [float((h.get("attributes") or {}).get("percentage") or 0) for h in holders[:10]]
            p["top10_holder_pct"] = round(sum(pcts), 4)
            p["top10_complete"] = len(holders) >= 10
            p["_sources"]["top10_holder_pct"] = \
                "CoinGecko API /onchain/networks/solana/tokens/{address}/top_holders"
    except Exception:
        pass
    return p

def live_pools(limit=10):
    data = cg_get("/onchain/networks/solana/new_pools", {"page": 1})
    return [enrich(map_pool(item)) for item in (data.get("data") or [])[:limit]]

def run(live=False, log=True):
    pools = live_pools() if live else MOCK_POOLS
    source = "CoinGecko API /onchain/networks/solana/new_pools" if live else "mock fixture (bundled)"
    memos = []
    for p in pools:
        s, v, r = score(p)
        m = memo(p, s, v, r, source)
        memos.append(m)
        if log:
            with open(ROOT / "data" / "decision-log.jsonl", "a") as f:
                f.write(json.dumps(m) + "\n")
    return memos

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="use CoinGecko API (needs COINGECKO_API_KEY env)")
    ap.add_argument("--no-log", action="store_true")
    a = ap.parse_args()
    print(json.dumps(run(a.live, not a.no_log), indent=2))
