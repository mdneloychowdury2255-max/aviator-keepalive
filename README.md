# aviator keepalive

24/7 crash-result pusher — no device, no browser.

- `game.dat` — gzip + 2-step XOR encrypted game HTML (plain HTML is not stored here)
- `push.py` — decrypts `game.dat`, extracts the 500-entry crash sequence, computes the
  current round from UTC time exactly like the game (ANC / CTD / PCT / GR) and PUTs
  `{crash, ts, round}` to `/Signal/aviator_results.json` at every round start
- `.github/workflows/keepalive.yml` — runs every 30 minutes, each run keeps pushing for
  55 minutes, so the node stays live all the time whether or not anyone opens the app

No secrets in this repo: the Firebase URL is public and the encrypted blob is useless
without the keys inside `push.py`.
