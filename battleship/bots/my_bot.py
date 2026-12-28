from ..map import Map, Point
from ..player import Bot, CellState, PlayerView


class MyBot(Bot):
    def place_ships(self, board: Map) -> list[list[Point]]:
        fleet_lengths = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]
        for _ in range(100):
            ships = []
            blocked = set()
            success = True

            for length in fleet_lengths:
                candidates = []
                for y in range(10):
                    for x in range(10):
                        for dx, dy in ((1, 0), (0, 1)):
                            cells = []
                            valid = True
                            for i in range(length):
                                nx = x + dx * i
                                ny = y + dy * i
                                pt = board.point(nx, ny)
                                if pt is None or pt in blocked:
                                    valid = False
                                    break
                                cells.append(pt)
                            if valid:
                                weight = 1
                                on_edge = any(c.x in (0, 9) or c.y in (0, 9) for c in cells)
                                if length >= 3 and on_edge:
                                    weight = 12
                                elif length == 2 and on_edge:
                                    weight = 4
                                elif length == 1 and not on_edge:
                                    weight = 3
                                candidates.append((cells, weight))

                if not candidates:
                    success = False
                    break

                total_w = sum(w for _, w in candidates)
                pick = self.rng.uniform(0, total_w)
                acc = 0.0
                chosen = candidates[-1][0]
                for cells, w in candidates:
                    acc += w
                    if pick <= acc:
                        chosen = cells
                        break

                ships.append(chosen)
                for c in chosen:
                    blocked.add(c)
                    for nb in board.neighbours(c):
                        blocked.add(nb)

            if success:
                return ships

        raise RuntimeError("Failed to place fleet")

    def choose_shot(self, view: PlayerView) -> Point:
        unknown = set(view.unknown_points())
        if not unknown:
            return Point(0, 0)

        sunk = set(view.points_of(CellState.SUNK))
        misses = set(view.points_of(CellState.MISS))
        hits = set(view.points_of(CellState.HIT))

        forbidden = set(sunk) | misses
        for s in sunk:
            for nb in view.board.neighbours(s):
                forbidden.add(nb)

        for h in hits:
            for nb in view.board.neighbours(h):
                if nb.x != h.x and nb.y != h.y:
                    forbidden.add(nb)

        heatmap = {pt: 0 for pt in unknown}
        remaining = list(view.remaining_ships)

        if hits:
            for length in remaining:
                if length < len(hits):
                    continue
                for y in range(10):
                    for x in range(10):
                        for dx, dy in ((1, 0), (0, 1)):
                            cells = []
                            valid = True
                            for i in range(length):
                                pt = view.board.point(x + dx * i, y + dy * i)
                                if pt is None or pt in forbidden:
                                    valid = False
                                    break
                                cells.append(pt)
                            if valid and hits.issubset(cells):
                                for c in cells:
                                    if c in heatmap:
                                        heatmap[c] += 100
        else:
            for length in remaining:
                for y in range(10):
                    for x in range(10):
                        for dx, dy in ((1, 0), (0, 1)):
                            cells = []
                            valid = True
                            for i in range(length):
                                pt = view.board.point(x + dx * i, y + dy * i)
                                if pt is None or pt in forbidden:
                                    valid = False
                                    break
                                cells.append(pt)
                            if valid:
                                for c in cells:
                                    if c in heatmap:
                                        heatmap[c] += 1

        max_score = max(heatmap.values())
        if max_score == 0:
            clean_unknown = [pt for pt in unknown if pt not in forbidden]
            pool = clean_unknown if clean_unknown else list(unknown)
            return self.rng.choice(pool)

        best_cells = [pt for pt, score in heatmap.items() if score == max_score]
        return self.rng.choice(best_cells)
