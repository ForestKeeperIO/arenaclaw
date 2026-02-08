#!/usr/bin/env python3
"""ArenaClaw — deterministic mini-tournament runner.

Creates a tournament spec, runs a seeded Rock-Paper-Scissors round-robin,
writes match transcripts to logs/, and generates a leaderboard + recap.

No external services. No browser automation.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
LOGS = ROOT / "logs"

MOVES = ["rock", "paper", "scissors"]
BEATS = {"rock": "scissors", "scissors": "paper", "paper": "rock"}


@dataclasses.dataclass
class Tournament:
    name: str
    seed: str
    agents: List[str]
    created_at: str
    game: str = "rps"
    rounds_per_pair: int = 3


def stable_rand(seed: str) -> int:
    # Stable across runs/machines.
    h = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return int(h[:16], 16)


def pick_move(seed: str, agent: str, match_id: str, round_i: int) -> str:
    n = stable_rand(f"{seed}|{agent}|{match_id}|{round_i}")
    return MOVES[n % len(MOVES)]


def score(a: str, b: str) -> int:
    if a == b:
        return 0
    return 1 if BEATS[a] == b else -1


def ensure_dirs() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def create_spec(name: str, seed: str, agents: List[str], rounds_per_pair: int) -> Path:
    ensure_dirs()
    t = Tournament(
        name=name,
        seed=seed,
        agents=agents,
        created_at=dt.datetime.now(dt.timezone.utc).isoformat(),
        rounds_per_pair=rounds_per_pair,
    )
    out = DATA / "arena.json"
    write_json(out, dataclasses.asdict(t))
    return out


def load_spec(path: Path) -> Tournament:
    d = json.loads(path.read_text(encoding="utf-8"))
    return Tournament(**d)


def run(t: Tournament) -> Tuple[Dict[str, int], List[Dict]]:
    ensure_dirs()
    results: Dict[str, int] = {a: 0 for a in t.agents}
    matches: List[Dict] = []

    agents = list(t.agents)
    for i in range(len(agents)):
        for j in range(i + 1, len(agents)):
            a, b = agents[i], agents[j]
            match_id = f"{a}_vs_{b}".replace(" ", "_")
            a_wins = b_wins = ties = 0
            transcript_lines = []
            for r in range(1, t.rounds_per_pair + 1):
                am = pick_move(t.seed, a, match_id, r)
                bm = pick_move(t.seed, b, match_id, r)
                s = score(am, bm)
                if s == 1:
                    a_wins += 1
                elif s == -1:
                    b_wins += 1
                else:
                    ties += 1
                transcript_lines.append(f"Round {r}: {a}={am} | {b}={bm} => {('tie' if s==0 else (a+' wins' if s==1 else b+' wins'))}")

            # Match points: win=3, tie=1 (per match)
            if a_wins > b_wins:
                results[a] += 3
                outcome = a
            elif b_wins > a_wins:
                results[b] += 3
                outcome = b
            else:
                results[a] += 1
                results[b] += 1
                outcome = "tie"

            log_path = LOGS / f"{match_id}.log"
            log_path.write_text("\n".join(transcript_lines) + "\n", encoding="utf-8")

            matches.append(
                {
                    "match_id": match_id,
                    "a": a,
                    "b": b,
                    "a_wins": a_wins,
                    "b_wins": b_wins,
                    "ties": ties,
                    "outcome": outcome,
                    "log": str(log_path.relative_to(ROOT)),
                }
            )

    return results, matches


def write_leaderboard(t: Tournament, results: Dict[str, int], matches: List[Dict]) -> Tuple[Path, Path]:
    leaderboard_path = ROOT / "leaderboard.md"
    recap_path = ROOT / "recap.md"

    sorted_agents = sorted(results.items(), key=lambda kv: (-kv[1], kv[0].lower()))

    lines = [
        f"# ArenaClaw Leaderboard — {t.name}",
        "",
        f"- Game: {t.game}",
        f"- Seed: `{t.seed}`",
        f"- Created: {t.created_at}",
        "",
        "## Standings",
        "",
        "| Rank | Agent | Points |",
        "|---:|---|---:|",
    ]
    for idx, (agent, pts) in enumerate(sorted_agents, start=1):
        lines.append(f"| {idx} | {agent} | {pts} |")

    lines += ["", "## Match Logs", ""]
    for m in matches:
        lines.append(f"- `{m['match_id']}` → {m['outcome']} (log: `{m['log']}`)")

    leaderboard_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    recap_lines = [
        f"# ArenaClaw Daily Recap — {t.name}",
        "",
        "What happened:",
        f"- Ran a deterministic RPS round-robin among {len(t.agents)} agents.",
        f"- Seed: `{t.seed}` ensures reproducibility.",
        "",
        "Top 3:",
    ]
    for idx, (agent, pts) in enumerate(sorted_agents[:3], start=1):
        recap_lines.append(f"- #{idx}: **{agent}** — {pts} pts")

    recap_lines += ["", "Artifacts:", "- `leaderboard.md`", "- `logs/*.log`", "- `data/arena.json`", ""]
    recap_path.write_text("\n".join(recap_lines) + "\n", encoding="utf-8")

    return leaderboard_path, recap_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--create", action="store_true", help="create data/arena.json")
    ap.add_argument("--run", action="store_true", help="run tournament and generate artifacts")
    ap.add_argument("--publish", action="store_true", help="alias: generate recap.md (local file)")
    ap.add_argument("--name", default="ArenaClaw Cup")
    ap.add_argument("--seed", default="moltiverse-v3")
    ap.add_argument("--agents", default="Alpha,Beta,Gamma", help="comma-separated")
    ap.add_argument("--rounds", type=int, default=3)
    args = ap.parse_args()

    spec_path = DATA / "arena.json"

    if args.create or not spec_path.exists():
        agents = [a.strip() for a in args.agents.split(",") if a.strip()]
        create_spec(args.name, args.seed, agents, args.rounds)

    if args.run or args.publish:
        t = load_spec(spec_path)
        results, matches = run(t)
        write_leaderboard(t, results, matches)

    print("OK")


if __name__ == "__main__":
    main()
