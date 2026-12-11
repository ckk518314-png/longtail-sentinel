# Demo script (<=3 min; demo.mp4 is 2:06, captions)

1. Problem: fresh Solana pools appear every minute; most are thin, young,
   or controlled by a few wallets.
2. Flow: CoinGecko onchain new_pools -> token info (GT Score,
   mint/freeze authority) -> top_holders -> deterministic score ->
   WATCH / MONITOR / AVOID memo.
3. Evidence: every number cites its source endpoint.
4. Unknown stays unknown: live check 2026-12-11 found gt_score often
   null and top_holders often empty on fresh pools; Sentinel scores
   neither way and never defaults missing evidence to 0.
5. Dashboard: static dashboard.html from memo JSON, no key in frontend
   (mock data labeled on screen).
6. Safety/honesty: key only in env, no custody/trading; scheduler,
   outcome ledger, wallet check are planned, not implemented.
7. Close: CoinGecko data at work on Solana, auditable verdicts.
   Data: CoinGecko API.
