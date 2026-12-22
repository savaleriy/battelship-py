from collections import Counter
from functools import lru_cache

from ..map import Map, Point
from ..player import Bot, CellState, PlayerView
from ..ship import random_placement, SHIP_LENGTHS


FLEET = tuple(sorted(SHIP_LENGTHS, reverse=True))


def coords(point: Point) -> tuple[int, int]:
    return point.x, point.y


@lru_cache(maxsize=16)
def geometry(width: int, height: int):
    cells = [(x, y) for y in range(height) for x in range(width)]

    near = {
        (x, y): frozenset(
            (nx, ny)
            for ny in range(max(0, y - 1), min(height, y + 2))
            for nx in range(max(0, x - 1), min(width, x + 2))
        )
        for x, y in cells
    }

    positions = {}
    for length in sorted(set(FLEET)):
        options = []
        directions = ((1, 0),) if length == 1 else ((1, 0), (0, 1))
        for x, y in cells:
            for dx, dy in directions:
                if x + dx * (length - 1) >= width:
                    continue
                if y + dy * (length - 1) >= height:
                    continue

                parts = tuple(
                    (x + dx * i, y + dy * i) for i in range(length)
                )
                body = frozenset(parts)
                halo = frozenset().union(*(near[p] for p in parts))
                options.append((parts, body, halo - body))
        positions[length] = options

    return near, positions


def sunk_lengths(sunk: set[tuple[int, int]]) -> Counter:
    unseen = set(sunk)
    counts = Counter()

    while unseen:
        stack = [unseen.pop()]
        length = 0
        while stack:
            x, y = stack.pop()
            length += 1
            for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if p in unseen:
                    unseen.remove(p)
                    stack.append(p)
        counts[length] += 1

    return counts


class Tereshchuk_Bot(Bot):

    def place_ships(self, board: Map) -> list[list[Point]]:
        return random_placement(board, self.rng)

    def choose_shot(self, view: PlayerView) -> Point:
        board = view.board
        near, positions = geometry(board.width, board.height)

        unknown = {coords(p): p for p in view.unknown_points()}
        if not unknown:
            raise RuntimeError("На поле больше нет клеток для выстрела")

        hits = {coords(p) for p in view.points_of(CellState.HIT)}
        remaining = Counter(FLEET)

        sunk_state = getattr(CellState, "SUNK", None)
        blocked = set()
        if sunk_state is not None:
            sunk = {coords(p) for p in view.points_of(sunk_state)}
            remaining -= sunk_lengths(sunk)
            for p in sunk:
                blocked.update(near[p])

        available = set(unknown) - blocked
        possible = available | hits
        hunt = Counter()
        finish = Counter()

        for length, count in sorted(remaining.items()):
            legal = [
                (parts, body)
                for parts, body, border in positions[length]
                if body <= possible
                and not body.isdisjoint(available)
                and border.isdisjoint(hits)
            ]
            if not legal:
                continue

            weight = count / len(legal)
            for parts, body in legal:
                matched = len(body & hits)
                for p in parts:
                    if p not in available:
                        continue
                    if matched:
                        finish[p] += weight * matched
                    else:
                        hunt[p] += weight

        scores = finish or hunt
        if scores:
            best = max(scores.values())
            choices = sorted(
                p for p, value in scores.items()
                if abs(value - best) < 1e-12
            )
        else:
            choices = sorted(available or unknown)

        return unknown[self.rng.choice(choices)]