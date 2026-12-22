from ..map import Map, Point
from ..player import Bot, CellState, PlayerView
from ..ship import random_placement


class Anikin_Bot(Bot):
    def place_ships(self, board: Map) -> list[list[Point]]:
        return random_placement(board, self.rng)

    def choose_shot(self, view: PlayerView) -> Point:
        forbidden: set[Point] = set(view.points_of(CellState.MISS))
        sunk_points = view.points_of(CellState.SUNK)
        forbidden.update(sunk_points)

        for sp in sunk_points:
            for nb in view.board.neighbours(sp):
                forbidden.add(nb)

        available = [p for p in view.unknown_points() if p not in forbidden]
        if not available:
            available = view.unknown_points()

        hits = view.points_of(CellState.HIT)
        if hits:
            targets = self._get_target_candidates(view, hits, forbidden)
            if targets:
                heatmap = self._build_heatmap(view, forbidden, hits)
                best_score = max(heatmap.get(t, 0) for t in targets)
                best_targets = [t for t in targets if heatmap.get(t, 0) == best_score]
                return self.rng.choice(best_targets)

        heatmap = self._build_heatmap(view, forbidden, hits)
        best_score = max(heatmap.get(p, 0) for p in available)
        best_points = [p for p in available if heatmap.get(p, 0) == best_score]

        return self.rng.choice(best_points)

    def _get_target_candidates(
        self, view: PlayerView, hits: list[Point], forbidden: set[Point]
    ) -> list[Point]:
        candidates: list[Point] = []

        if len(hits) >= 2:
            xs = {h.x for h in hits}
            ys = {h.y for h in hits}

            if len(xs) == 1:
                x = hits[0].x
                min_y = min(h.y for h in hits)
                max_y = max(h.y for h in hits)
                for ny in (min_y - 1, max_y + 1):
                    pt = view.board.point(x, ny)
                    if pt is not None and view.state(pt) is CellState.UNKNOWN and pt not in forbidden:
                        candidates.append(pt)
                if candidates:
                    return candidates

            if len(ys) == 1:
                y = hits[0].y
                min_x = min(h.x for h in hits)
                max_x = max(h.x for h in hits)
                for nx in (min_x - 1, max_x + 1):
                    pt = view.board.point(nx, y)
                    if pt is not None and view.state(pt) is CellState.UNKNOWN and pt not in forbidden:
                        candidates.append(pt)
                if candidates:
                    return candidates

        for hit in hits:
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                pt = view.board.point(hit.x + dx, hit.y + dy)
                if (
                    pt is not None
                    and view.state(pt) is CellState.UNKNOWN
                    and pt not in forbidden
                    and pt not in candidates
                ):
                    candidates.append(pt)

        return candidates

    def _build_heatmap(
        self, view: PlayerView, forbidden: set[Point], hits: list[Point]
    ) -> dict[Point, int]:
        weights: dict[Point, int] = {p: 0 for p in view.unknown_points()}
        hits_set = set(hits)

        for ship_len in view.remaining_ships:
            for x in range(10):
                for y in range(10):
                    if x + ship_len <= 10:
                        cells = [view.board.point(x + i, y) for i in range(ship_len)]
                        if all(c is not None and c not in forbidden for c in cells):
                            overlap = sum(1 for c in cells if c in hits_set)
                            bonus = 100 * overlap if overlap > 0 else 1
                            for c in cells:
                                if c not in hits_set:
                                    weights[c] = weights.get(c, 0) + bonus

                    if ship_len > 1 and y + ship_len <= 10:
                        cells = [view.board.point(x, y + i) for i in range(ship_len)]
                        if all(c is not None and c not in forbidden for c in cells):
                            overlap = sum(1 for c in cells if c in hits_set)
                            bonus = 100 * overlap if overlap > 0 else 1
                            for c in cells:
                                if c not in hits_set:
                                    weights[c] = weights.get(c, 0) + bonus

        return weights

