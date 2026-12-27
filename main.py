#!/usr/bin/env python3
"""Benchmark bots, run a round-robin tournament, and export replays."""

import argparse
import itertools

from battleship.bots import (
    Anikin_Bot,
    Belinskaya_Bot,
    Berdnikov_Bot,
    HuntBot,
    Ilyin_Bot,
    Kozhemyachenko_Bot,
    Litosov_Bot,
    MyBot,
    Namdakov_Bot,
    Napuda_Bot,
    ParityBot,
    Rubtsova_Bot,
    RandomBot,
    Tereshchenko_Bot,
    Tereshchuk_Bot,
    Tsydenova_Bot,
    Ulanov_bot,
    Vedernikov_Bot,
    Vdovin_Bot,
)
from battleship.exporter import write_replay
from battleship.recorder import Recorder
from battleship.simulator import play_series, print_series

BOTS = {
    "RandomBot": RandomBot,
    "HuntBot": HuntBot,
    "ParityBot": ParityBot,
    "MyBot": MyBot,
    "Litosov_Bot": Litosov_Bot,
    "Tereshchenko_Bot": Tereshchenko_Bot,
    "Belinskaya_Bot": Belinskaya_Bot,
    "Napuda_Bot": Napuda_Bot,
    "Kozhemyachenko_Bot": Kozhemyachenko_Bot,
    "Berdnikov_Bot": Berdnikov_Bot,
    "Vedernikov_Bot": Vedernikov_Bot,
    "Tereshchuk_Bot": Tereshchuk_Bot,
    "Rubtsova_Bot": Rubtsova_Bot,
    "Ilyin_Bot": Ilyin_Bot,
    "Namdakov_Bot": Namdakov_Bot,
    "Vdovin_Bot": Vdovin_Bot,
    "Anikin_Bot": Anikin_Bot,
    "Tsydenova_Bot": Tsydenova_Bot,
    "Ulanov_bot" : Ulanov_bot,
}

# Bots the benchmark compares against. MyBot is the student's working copy, so it
# only shows up as an opponent when requested explicitly with --opponent.
REFERENCE_BOTS = ["RandomBot", "HuntBot", "ParityBot"]

# Participants of the round-robin by default: the bots students submitted.
STUDENT_BOTS = [
    "Litosov_Bot",
    "Tereshchenko_Bot",
    "Belinskaya_Bot",
    "Napuda_Bot",
    "Kozhemyachenko_Bot",
    "Berdnikov_Bot",
    "Vedernikov_Bot",
    "Tereshchuk_Bot",
    "Rubtsova_Bot",
    "Ilyin_Bot",
    "Namdakov_Bot",
    "Vdovin_Bot",
    "Anikin_Bot",
    "Tsydenova_Bot",
    "Ulanov_bot",
]


def run_tournament(names: list[str], games: int, seed: int | None) -> None:
    """Play every pair once and print the standings."""
    stats = {name: {"wins": 0, "losses": 0, "shots": 0, "invalid": 0} for name in names}
    pairs = list(itertools.combinations(names, 2))
    print(
        f"Round-robin: {len(names)} bots, {len(pairs)} pairs, "
        f"{games} games each (seed={seed})\n"
    )

    for number, (a, b) in enumerate(pairs, 1):
        print(f"[{number}/{len(pairs)}] {a} vs {b} ...", end="", flush=True)
        result = play_series(BOTS[a], BOTS[b], games, seed=seed)
        wins_a, wins_b = result["wins"]
        shots_a, shots_b = result["avg_shots_total"]
        invalid_a, invalid_b = result["invalid_shots"]

        stats[a]["wins"] += wins_a
        stats[a]["losses"] += wins_b
        stats[a]["shots"] += round(shots_a * games)
        stats[a]["invalid"] += invalid_a
        stats[b]["wins"] += wins_b
        stats[b]["losses"] += wins_a
        stats[b]["shots"] += round(shots_b * games)
        stats[b]["invalid"] += invalid_b
        print(f" {wins_a}:{wins_b}")

    games_played = games * (len(names) - 1)
    rows = []
    for name, row in stats.items():
        average = row["shots"] / games_played if games_played else 0.0
        rows.append((name, row["wins"], row["losses"], average, row["invalid"]))
    rows.sort(key=lambda row: (-row[1], row[3], row[0]))

    print("\nplace  bot                     wins  losses  avg shots  invalid")
    rank = 0
    previous = None
    for index, (name, wins, losses, average, invalid) in enumerate(rows, 1):
        key = (wins, round(average, 2))
        if key != previous:
            rank = index
            previous = key
        print(
            f"{rank:>5}  {name:<22} {wins:>5}  {losses:>6}  {average:>9.1f}  {invalid:>7}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Battleship bot benchmark")
    parser.add_argument(
        "--games", "-g", type=int, default=None,
        help="games per matchup (default: 1000; 100 for --tournament)",
    )
    parser.add_argument("--seed", "-s", type=int, default=None, help="random seed")
    parser.add_argument(
        "--bot", "-b", choices=list(BOTS), default=None,
        help="bot to benchmark (default: ParityBot)",
    )
    parser.add_argument(
        "--opponent",
        choices=list(BOTS),
        default=None,
        help="play against a single bot instead of benchmarking all reference bots",
    )
    parser.add_argument(
        "--export-json",
        type=str,
        default=None,
        metavar="PATH",
        help="save a replay JSON (requires --opponent) for the web viewer",
    )
    parser.add_argument(
        "--tournament", action="store_true",
        help="round-robin tournament between student bots",
    )
    parser.add_argument(
        "--tournament-bots", nargs="+", choices=list(BOTS), default=None,
        metavar="BOT",
        help="tournament participants (default: all student bots)",
    )
    args = parser.parse_args()

    if args.tournament_bots is not None and not args.tournament:
        parser.error("--tournament-bots requires --tournament")

    if args.tournament:
        if args.bot is not None or args.opponent is not None:
            parser.error("--tournament cannot be combined with --bot or --opponent")
        if args.export_json is not None:
            parser.error("--tournament cannot be combined with --export-json")
        names = list(dict.fromkeys(args.tournament_bots or STUDENT_BOTS))
        if len(names) < 2:
            parser.error("--tournament needs at least two bots")
        games = args.games if args.games is not None else 100
        if games < 1:
            parser.error("--games must be at least 1")
        run_tournament(names, games, args.seed)
        return

    games = args.games if args.games is not None else 1000
    if games < 1:
        parser.error("--games must be at least 1")
    if args.export_json is not None and args.opponent is None:
        parser.error("--export-json requires --opponent")

    bot_name = args.bot or "ParityBot"
    my_bot = BOTS[bot_name]

    if args.opponent is not None:
        recorder = Recorder() if args.export_json else None
        result = play_series(
            my_bot, BOTS[args.opponent], games, seed=args.seed, recorder=recorder
        )
        print_series(result)
        if recorder is not None:
            path = write_replay(args.export_json, recorder)
            print(f"Replay saved to {path}")
        return

    print(f"{bot_name} vs reference bots, {games} games each (seed={args.seed}):\n")
    for name in REFERENCE_BOTS:
        ref = BOTS[name]
        if ref is my_bot:
            continue
        result = play_series(my_bot, ref, games, seed=args.seed)
        rate = result["win_rate"][0] * 100
        avg = result["avg_shots_to_win"][0]
        invalid = result["invalid_shots"][0]
        print(
            f"  vs {name:<10}  {bot_name} wins {rate:5.1f}%  (avg {avg:5.1f} shots to win)"
            + (f"  invalid shots: {invalid}" if invalid else "")
        )


if __name__ == "__main__":
    main()
