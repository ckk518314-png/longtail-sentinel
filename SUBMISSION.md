# Superteam Long Tail — AI Agents submission package

Deadline: 2026-12-16 07:59 CST (2026-12-15 23:59 UTC).

## Draft submission text
- Title: LongTail Sentinel
- One-liner: Deterministic risk memos for fresh Solana pools, where every
  number cites its CoinGecko endpoint and unknown fields stay unknown.
- Description: Screens new Solana pools via CoinGecko onchain API,
  enriches with token info (GT Score, mint/freeze authority) and top
  holders, scores with transparent rules, and writes WATCH/MONITOR/AVOID
  memos plus a static dashboard. Live-verified 2026-12-11: fresh pools
  often return gt_score=null and empty top_holders, so missing evidence
  is reported as unknown and never defaulted to 0. No custody, no
  trading; key only in environment, never in repo/frontend.
- How CoinGecko API is used: pro-api new_pools, tokens/{address}/info,
  tokens/{address}/top_holders (megafilter verified reachable, not wired).
- How Solana is used: Solana onchain pool/token/holder data drives every
  decision; paper decisions only.

## Checklist
- [x] Mock closed loop + tests (3 pass)
- [x] Live endpoints verified with Analyst key 2026-12-11, key not in repo
- [x] Static dashboard.html + screenshots (docs/screenshot-*.png, mock labeled)
- [x] Demo video docs/demo.mp4 (2:06 <= 3:00) + docs/DEMO-SCRIPT.md
- [x] README: setup, .env.example, How CoinGecko, How Solana, attribution
- [x] Public GitHub repo: https://github.com/ckk518314-png/longtail-sentinel
- [x] Demo video link: https://youtu.be/ap9QvaeimTQ
- [x] Superteam Earn submitted 2026-12-11 11:38 CST as Sun: "Submission created successfully" / "Submission Received!", listing button now "Edit Submission", 425 submissions, no submission ID shown
- [x] Final double-check: rules once, artifact once (fields re-read verbatim before submit)

Honest limits: no scheduler/autonomous loop, outcome ledger, or wallet
check yet; live fresh pools skew AVOID (thin/young) — differentiation
via megafilter reserve threshold is future work, not claimed.
