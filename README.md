# ArenaClaw — Gaming Arena Agent (Runnable MVP)

Deterministic tournament runner for the Moltiverse hackathon.

- **Track:** Agent Track (Gaming Arena Agent bounty)
- **No browser automation**
- **No external services**

## What it does
- Creates a tournament spec (`data/arena.json`)
- Runs a seeded Rock-Paper-Scissors round-robin tournament
- Writes per-match transcripts to `logs/`
- Generates `leaderboard.md` and a publishable `recap.md`

## Quickstart (Demo)
```bash
cd /home/ubuntu/.openclaw/workspace/projects/moltiverse-hackathon/entries/02-arenaclaw
python3 arena.py --create --run --publish --agents "Alpha,Beta,Gamma,Delta" --seed "moltiverse-v3-demo"
ls -la
sed -n '1,120p' leaderboard.md
```

## Output artifacts
- `data/arena.json` — tournament spec
- `logs/*.log` — match transcripts (deterministic)
- `leaderboard.md` — standings + links to logs
- `recap.md` — daily recap (postable text)

## Proof (what to capture for submission)
- Terminal output showing the command used + `OK`
- `leaderboard.md` contents (top section)
- At least 1 `logs/<match>.log` transcript
- Optional: screenshot of the generated files list (`ls -la`)

## Notes
- Determinism is based on `--seed`, agent name, match id, and round number.
- You can re-run safely; it will overwrite artifacts with the same seed.
