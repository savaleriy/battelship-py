
"""Search for a strong defensive fleet placement."""

import random

from battleship.map import Map, Point
from battleship.ship import random_placement, validate_fleet
from battleship.engine import Fleet, ShotResult
from battleship.player import PlayerView, CellState
from battleship.bots import RandomBot, HuntBot, ParityBot


OPPONENTS = {
    "RandomBot": RandomBot,
    "HuntBot": HuntBot,
    "ParityBot": ParityBot,
}

# Number of candidate fleets to generate.
CANDIDATES = 30

# Number of test games against each opponent.
GAMES_PER_OPPONENT = 50

# Number of games for final validation.
VALIDATION_GAMES = 500

SEED = 42


def test_placement(board, placement, bot_class, seed):
    """Measure how many shots an opponent needs to sink a fleet."""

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
            raise RuntimeError(f"Invalid shot: {point}")

        shots += 1
        result = fleet.shoot(point)

        if result is ShotResult.MISS:
            grid[point] = CellState.MISS

        elif result is ShotResult.HIT:
            grid[point] = CellState.HIT

        elif result is ShotResult.SUNK:
            ship = fleet.ship_at(point)

            for cell in ship.points:
                grid[cell] = CellState.SUNK

    return shots


def evaluate_placement(board, placement, games, seed):
    """Evaluate one fleet against all reference bots."""

    scores = {}

    for name, bot_class in OPPONENTS.items():
        total_shots = 0

        for game in range(games):
            total_shots += test_placement(
                board,
                placement,
                bot_class,
                seed + game,
            )

        scores[name] = total_shots / games

    overall = sum(scores.values()) / len(scores)

    return overall, scores


def validate_best(board, best_placement, seed):
    """Compare the selected fleet against ordinary random placement."""

    print("\n========== FINAL VALIDATION ==========")

    for name, bot_class in OPPONENTS.items():
        best_total = 0
        random_total = 0

        for game in range(VALIDATION_GAMES):
            opponent_seed = seed + game

            best_total += test_placement(
                board,
                best_placement,
                bot_class,
                opponent_seed,
            )

            random_fleet = random_placement(
                board,
                random.Random(seed + 100000 + game),
            )

            random_total += test_placement(
                board,
                random_fleet,
                bot_class,
                opponent_seed,
            )

        best_avg = best_total / VALIDATION_GAMES
        random_avg = random_total / VALIDATION_GAMES

        print(f"\n{name}:")
        print(f"  Optimized placement: {best_avg:.2f}")
        print(f"  Random placement:    {random_avg:.2f}")
        print(f"  Difference:          {best_avg - random_avg:+.2f}")


def main():
    board = Map()
    rng = random.Random(SEED)

    candidates = []

    print("Generating and evaluating fleets...")

    for i in range(CANDIDATES):
        placement = random_placement(board, rng)

        score, details = evaluate_placement(
            board,
            placement,
            GAMES_PER_OPPONENT,
            SEED,
        )

        candidates.append((score, placement, details))

        print(
            f"Candidate {i + 1:02d}/{CANDIDATES}: "
            f"{score:.2f} shots"
        )

    candidates.sort(key=lambda item: item[0], reverse=True)

    print("\n========== TOP 5 FLEETS ==========")

    for rank, (score, placement, details) in enumerate(
        candidates[:5],
        start=1,
    ):
        print(f"\n#{rank} — {score:.2f} shots")

        for name, value in details.items():
            print(f"  {name}: {value:.2f}")

        for ship in placement:
            print("  " + " - ".join(point.label() for point in ship))

    best_score, best_placement, _ = candidates[0]

    print("\n========== SELECTED FLEET ==========")
    print(f"Score: {best_score:.2f}")

    validate_best(
        board,
        best_placement,
        SEED + 200000,
    )


if __name__ == "__main__":
    main()
