import sys; sys.path.insert(0, "src")
from sentinel import run, score, MOCK_POOLS, map_pool, _authority

def test_closed_loop():
    memos = run(live=False, log=False)
    assert len(memos) == 3
    by = {m["token"]: m for m in memos}
    assert by["BRAVO"]["verdict"] == "AVOID"      # live mint + thin liq + concentrated
    assert by["CHARLIE"]["verdict"] == "WATCH"
    assert all(m["evidence"] for m in memos)       # every verdict grounded

def test_score_bounds():
    for p in MOCK_POOLS:
        s, v, r = score(p)
        assert 0 <= s <= 100 and r

def test_live_mapping_unknowns_not_fabricated():
    # Shape verified against live new_pools 2026-12-11.
    item = {"id": "solana_PoolX", "attributes": {
        "name": "X / SOL", "reserve_in_usd": "50000", "pool_created_at": "2026-12-11T00:00:00Z",
        "volume_usd": {"h24": "1234"}, "price_change_percentage": {"h24": "5"}},
        "relationships": {"base_token": {"data": {"id": "solana_TokenX"}}}}
    p = map_pool(item)
    assert p["token_address"] == "TokenX" and p["liquidity_usd"] == 50000
    assert p["gt_score"] is None and p["top10_holder_pct"] is None
    assert p["mint_authority"] == "unknown"
    s, v, r = score(p)  # unknowns must not add or subtract points
    assert any("unknown" in x for x in r)
    assert _authority("no") is None and _authority(None) == "unknown"
    assert _authority("SomeAuth") == "SomeAuth"

if __name__ == "__main__":
    test_closed_loop(); test_score_bounds(); test_live_mapping_unknowns_not_fabricated()
    print("OK 3 tests")
