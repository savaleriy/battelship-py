from __future__ import annotations

from ..map import Map, Point
from ..player import Bot, CellState, PlayerView
from ..ship import SHIP_LENGTHS


class Vdovin_Bot(Bot):
    def place_ships(self, board: Map) -> list[list[Point]]:
        edge_cells = [
            p
            for p in board.points()
            if p.x in (0, board.width - 1) or p.y in (0, board.height - 1)
        ]

        while True:
            ships: list[list[Point]] = []
            blocked: set[Point] = set()
            failed = False

            for length in sorted(SHIP_LENGTHS, reverse=True):
                placed = False
                prefer_edge = length >= 2 and self.rng.random() < 0.85

                for _ in range(300):
                    if prefer_edge and edge_cells:
                        start = self.rng.choice(edge_cells)
                        if start.x in (0, board.width - 1) and start.y not in (0, board.height - 1):
                            horizontal = False
                        elif start.y in (0, board.height - 1) and start.x not in (0, board.width - 1):
                            horizontal = True
                        else:
                            horizontal = self.rng.randrange(2) == 0

                        x, y = start.x, start.y
                        if horizontal and x + length > board.width:
                            x = board.width - length
                        if not horizontal and y + length > board.height:
                            y = board.height - length
                    else:
                        horizontal = self.rng.randrange(2) == 0
                        if horizontal:
                            x = self.rng.randrange(board.width - length + 1)
                            y = self.rng.randrange(board.height)
                        else:
                            x = self.rng.randrange(board.width)
                            y = self.rng.randrange(board.height - length + 1)

                    if horizontal:
                        cells = [board.point(x + i, y) for i in range(length)]
                    else:
                        cells = [board.point(x, y + i) for i in range(length)]

                    if all(c is not None and c not in blocked for c in cells):
                        valid_cells = [c for c in cells if c is not None]
                        ships.append(valid_cells)
                        for c in valid_cells:
                            blocked.add(c)
                            blocked.update(board.neighbours(c))
                        placed = True
                        break

                if not placed:
                    failed = True
                    break

            if not failed:
                return ships

    def choose_shot(self, view: PlayerView) -> Point:
        board = view.board
        forbidden: set[Point] = set()

        sunk_cells = view.points_of(CellState.SUNK)
        for p in sunk_cells:
            forbidden.update(board.neighbours(p))

        hits = view.points_of(CellState.HIT)
        for h in hits:
            for n in board.neighbours(h):
                if n.x != h.x and n.y != h.y:
                    forbidden.add(n)

        blocked = set(view.points_of(CellState.MISS)) | set(sunk_cells) | forbidden

        candidates = [p for p in view.unknown_points() if p not in forbidden]
        if not candidates:
            candidates = view.unknown_points()

        if hits:
            hit_set = set(hits)
            target_scores: dict[Point, int] = {}

            aligned_targets: list[Point] = []
            for h in hits:
                if board.point(h.x - 1, h.y) in hit_set or board.point(h.x + 1, h.y) in hit_set:
                    for dx in (-1, 1):
                        nx = h.x + dx
                        while board.point(nx, h.y) in hit_set:
                            nx += dx
                        cand = board.point(nx, h.y)
                        if cand is not None and cand in candidates:
                            aligned_targets.append(cand)
                if board.point(h.x, h.y - 1) in hit_set or board.point(h.x, h.y + 1) in hit_set:
                    for dy in (-1, 1):
                        ny = h.y + dy
                        while board.point(h.x, ny) in hit_set:
                            ny += dy
                        cand = board.point(h.x, ny)
                        if cand is not None and cand in candidates:
                            aligned_targets.append(cand)

            prob_map = self._build_probability_map(board, view.remaining_ships, blocked, hit_set)

            pool = aligned_targets if aligned_targets else [
                n
                for h in hits
                for n in board.neighbours(h)
                if (n.x == h.x or n.y == h.y) and n in candidates
            ]

            if pool:
                for p in pool:
                    target_scores[p] = prob_map.get(p, 1)
                max_score = max(target_scores.values())
                best = [p for p, sc in target_scores.items() if sc == max_score]
                return self.rng.choice(best)

        prob_map = self._build_probability_map(board, view.remaining_ships, blocked, set())

        min_ship_len = min(view.remaining_ships) if view.remaining_ships else 1
        if min_ship_len > 1:
            parity_candidates = [
                p for p in candidates if (p.x + p.y) % min_ship_len == 0
            ]
            if parity_candidates:
                candidates = parity_candidates

        best_score = max((prob_map.get(p, 0) for p in candidates), default=0)
        best_points = [p for p in candidates if prob_map.get(p, 0) == best_score]

        return self.rng.choice(best_points if best_points else candidates)

    @staticmethod
    def _build_probability_map(
        board: Map,
        remaining_ships: list[int],
        blocked: set[Point],
        hits: set[Point],
    ) -> dict[Point, int]:
        scores: dict[Point, int] = {p: 0 for p in board.points()}

        for length in remaining_ships:
            for y in range(board.height):
                for x in range(board.width - length + 1):
                    segment = [board.point(x + i, y) for i in range(length)]
                    if any(c is None or c in blocked for c in segment):
                        continue
                    valid_seg = [c for c in segment if c is not None]
                    hit_overlap = sum(1 for c in valid_seg if c in hits)
                    weight = 1 + hit_overlap * 10
                    for c in valid_seg:
                        if c not in hits:
                            scores[c] += weight

            if length > 1:
                for x in range(board.width):
                    for y in range(board.height - length + 1):
                        segment = [board.point(x, y + i) for i in range(length)]
                        if any(c is None or c in blocked for c in segment):
                            continue
                        valid_seg = [c for c in segment if c is not None]
                        hit_overlap = sum(1 for c in valid_seg if c in hits)
                        weight = 1 + hit_overlap * 10
                        for c in valid_seg:
                            if c not in hits:
                                scores[c] += weight

        return scores
