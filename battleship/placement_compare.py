
"""Compare Bob's best placement against random placement."""

import random

from battleship.map import Map
from battleship.ship import random_placement, validate_fleet
from battleship.player import Bot
from battleship.engine import Fleet, ShotResult
from battleship.player import PlayerView, CellState
from battleship.bots import RandomBot, HuntBot, ParityBot


OPPONENTS = {
    "RandomBot": RandomBot,
    "HuntBot": HuntBot,
    "ParityBot": ParityBot,
}


def get_best_placement(board):
    """Previously discovered best placement."""

    coordinates = [
        [(4, 2), (5, 2), (6, 2), (7, 2)],
        [(7, 5), (7, 6), (7, 7)],
        [(9, 2), (9, 3), (9, 4)],
        [(1, 7), (1, 8)],
        [(3, 7), (3, 8)],
        [(1, 3), (1, 4)],
        [(1, 0)],
        [(5, 8)],
        [(9, 0)],
        [(7, 0)],
    ]

    return [
        [board.point(x, y) for x, y in ship]
        for ship in coordinates
    ]


def test_placement(board, placement, bot_class, seed):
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
            not isinstance(point, type(board.point(0, 0)))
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

        else:
            ship = fleet.ship_at(point)
            for cell in ship.points:
                grid[cell] = CellState.SUNK

    return shots


def main():
    games = 1000
    seed = 42

    board = Map()
    best = get_best_placement(board)
    validate_fleet(board, best)

    results = {}

    for name, bot_class in OPPONENTS.items():
        best_scores = []
        random_scores = []

        for game in range(games):
            opponent_seed = seed + game
            placement_seed = seed + 100000 + game

            random_fleet = random_placement(
                board,
                random.Random(placement_seed),
            )

            best_shots = test_placement(
                board,
                best,
                bot_class,
                opponent_seed,
            )

            random_shots = test_placement(
                board,
                random_fleet,
                bot_class,
                opponent_seed,
            )

            best_scores.append(best_shots)
            random_scores.append(random_shots)

        best_avg = sum(best_scores) / games
        random_avg = sum(random_scores) / games

        results[name] = (best_avg, random_avg)

        print(f"\n{name}:")
        print(f"  Best placement:   {best_avg:.2f}")
        print(f"  Random placement: {random_avg:.2f}")
        print(f"  Difference:       {best_avg - random_avg:+.2f}")

    best_total = sum(v[0] for v in results.values()) / len(results)
    random_total = sum(v[1] for v in results.values()) / len(results)

    print("\n========== FINAL RESULT ==========")
    print(f"Best placement:   {best_total:.2f}")
    print(f"Random placement: {random_total:.2f}")
    print(f"Difference:       {best_total - random_total:+.2f}")


if __name__ == "__main__":
    main()
