
"""Tests different fleet placements against reference bots."""

import argparse
import random

from battleship.map import Map, Point
from battleship.player import Bot, PlayerView, CellState
from battleship.ship import random_placement, validate_fleet
from battleship.engine import Fleet, ShotResult
from battleship.bots import RandomBot, HuntBot, ParityBot


OPPONENTS = {
    "RandomBot": RandomBot,
    "HuntBot": HuntBot,
    "ParityBot": ParityBot,
}


def test_placement(
    board: Map,
    placement: list[list[Point]],
    bot_class: type[Bot],
    seed: int,
) -> int:
    """Count shots an opponent needs to sink a fixed fleet."""

    ships = validate_fleet(board, placement)
    fleet = Fleet(board, ships)

    bot = bot_class(bot_class.__name__, seed=seed)
    grid = {}
    shots = 0

    while not fleet.all_sunk():
        view = PlayerView(
            board,
            grid,
            fleet.remaining_lengths(),
            shots,
        )

        point = bot.take_turn(view)

        if (
            not isinstance(point, Point)
            or board.point(point.x, point.y) is None
            or point in grid
        ):
            raise RuntimeError(
                f"{bot.name} returned an invalid shot: {point}"
            )

        shots += 1
        result = fleet.shoot(point)

        if result is ShotResult.MISS:
            grid[point] = CellState.MISS

        elif result is ShotResult.HIT:
            grid[point] = CellState.HIT

        else:
            ship = fleet.ship_at(point)
            for cell in ship.points:
                grid[cell] = CellState.SUNK

    return shots


def evaluate_placement(
    board: Map,
    placement: list[list[Point]],
    games: int,
    seed: int,
) -> dict:
    """Evaluate one placement against all reference bots."""

    results = {}

    for name, bot_class in OPPONENTS.items():
        scores = []

        for game in range(games):
            game_seed = seed + game
            shots = test_placement(
                board,
                placement,
                bot_class,
                game_seed,
            )
            scores.append(shots)

        results[name] = sum(scores) / len(scores)

    results["average"] = (
        sum(results.values()) / len(OPPONENTS)
    )

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Test Battleship fleet placements"
    )
    parser.add_argument("--candidates", type=int, default=50)
    parser.add_argument("--games", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)

    args = parser.parse_args()

    if args.candidates < 1 or args.games < 1:
        parser.error("candidates and games must be positive")

    board = Map()
    rng = random.Random(args.seed)

    results = []

    print(
        f"Testing {args.candidates} placements, "
        f"{args.games} games per opponent\n"
    )

    for index in range(args.candidates):
        placement = random_placement(board, rng)

        scores = evaluate_placement(
            board,
            placement,
            args.games,
            args.seed + 10000,
        )

        results.append((scores["average"], placement, scores))

        print(
            f"[{index + 1:>3}/{args.candidates}] "
            f"Random: {scores['RandomBot']:.1f} | "
            f"Hunt: {scores['HuntBot']:.1f} | "
            f"Parity: {scores['ParityBot']:.1f} | "
            f"Average: {scores['average']:.1f}"
        )

    results.sort(key=lambda item: item[0], reverse=True)

    print("\n========== BEST PLACEMENT ==========")

    best_score, best_placement, best_results = results[0]

    print(f"Average shots: {best_score:.2f}")

    for name in OPPONENTS:
        print(f"{name}: {best_results[name]:.2f}")

    print("\nShips:")

    for ship in best_placement:
        print("  " + " - ".join(point.label() for point in ship))


if __name__ == "__main__":
    main()
