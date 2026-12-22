from collections import Counter

from ..map import Map, Point
from ..player import Bot, CellState, PlayerView
from ..ship import SHIP_LENGTHS

_POINTS = tuple(tuple(Point(x, y) for x in range(10)) for y in range(10))
_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
_DIAGS = ((-1, -1), (1, -1), (-1, 1), (1, 1))

_NEIGHBOURS_IDX = tuple(
    tuple(
        (y + dy) * 10 + (x + dx)
        for dy in (-1, 0, 1)
        for dx in (-1, 0, 1)
        if (dx or dy) and 0 <= x + dx < 10 and 0 <= y + dy < 10
    )
    for y in range(10)
    for x in range(10)
)
_ORTHO_IDX = tuple(
    tuple((y + dy) * 10 + (x + dx) for dx, dy in _DIRS if 0 <= x + dx < 10 and 0 <= y + dy < 10)
    for y in range(10)
    for x in range(10)
)
_DIAG_IDX = tuple(
    tuple((y + dy) * 10 + (x + dx) for dx, dy in _DIAGS if 0 <= x + dx < 10 and 0 <= y + dy < 10)
    for y in range(10)
    for x in range(10)
)
_SHIP_SEGMENTS: dict[int, tuple[tuple[int, ...], ...]] = {
    length: tuple(
        tuple((y + i * dy) * 10 + (x + i * dx) for i in range(length))
        for dx, dy in ((1, 0), (0, 1))
        for x in range(10 - (length - 1 if dx else 0))
        for y in range(10 - (length - 1 if dy else 0))
    )
    for length in sorted(set(SHIP_LENGTHS), reverse=True)
}
_PLACE_ORDER = ((4, None), (3, None), (3, None), (2, None), (2, None), (2, None), (1, 0), (1, 0), (1, 1), (1, 1))


class Ilyin_Bot(Bot):
    def _placement_heatmap(self, blocked: list[bool], lengths: list[int]) -> list[int]:
        heat = [0] * 100
        for length, count in Counter(lengths).items():
            for seg in _SHIP_SEGMENTS[length]:
                if not any(blocked[i] for i in seg):
                    for i in seg:
                        heat[i] += count
        return heat

    def place_ships(self, board: Map) -> list[list[Point]]:
        for _ in range(500):
            ships: list[list[Point]] = []
            blocked = [False] * 100
            failed = False

            for idx_slot, (length, parity) in enumerate(_PLACE_ORDER):
                heat = self._placement_heatmap(blocked, list(SHIP_LENGTHS)[idx_slot + 1 :])
                max_heat = max(heat) if heat else 0
                candidates, weights = [], []

                for seg in _SHIP_SEGMENTS[length]:
                    if parity is not None and ((seg[0] // 10) + (seg[0] % 10)) % 2 != parity:
                        continue
                    if any(blocked[i] for i in seg):
                        continue
                    cold = (max_heat * len(seg) + 1) - sum(heat[i] for i in seg)
                    candidates.append(seg)
                    weights.append(float(cold * cold))

                if not candidates:
                    failed = True
                    break

                chosen = self.rng.choices(candidates, weights=weights, k=1)[0]
                ships.append([_POINTS[i // 10][i % 10] for i in chosen])
                for i in chosen:
                    blocked[i] = True
                    for nb in _NEIGHBOURS_IDX[i]:
                        blocked[nb] = True

            if not failed:
                return ships

        raise RuntimeError("Failed to place ships after maximum attempts")

    def _build_state_and_heatmap(self, view: PlayerView, remaining: list[int], hits: list[Point]) -> tuple[list[int], list[int]]:
        grid = [0] * 100
        for y in range(10):
            for x in range(10):
                idx = y * 10 + x
                st = view.state(_POINTS[y][x])
                if st is CellState.HIT:
                    grid[idx] = 1
                    for d in _DIAG_IDX[idx]:
                        if grid[d] == 0:
                            grid[d] = 2
                elif st is CellState.MISS:
                    grid[idx] = 2
                elif st is CellState.SUNK:
                    grid[idx] = 2
                    for nb in _NEIGHBOURS_IDX[idx]:
                        grid[nb] = 2

        heatmap = [0] * 100
        hit_idxs = {pt.y * 10 + pt.x for pt in hits}
        require_hit = bool(hit_idxs)

        for length, count in Counter(remaining or SHIP_LENGTHS).items():
            if length < 1:
                continue
            for seg in _SHIP_SEGMENTS[length]:
                if any(grid[i] == 2 for i in seg):
                    continue
                hit_count = sum(1 for i in seg if grid[i] == 1)
                if require_hit and hit_count == 0:
                    continue
                if require_hit:
                    seg_set = set(seg)
                    if any(nb in hit_idxs and nb not in seg_set for i in seg for nb in _NEIGHBOURS_IDX[i]):
                        continue
                score = (hit_count * hit_count * 10 * count) if require_hit else count
                for i in seg:
                    if grid[i] == 0:
                        heatmap[i] += score

        return grid, heatmap

    def _pick_best(self, idxs: list[int], heatmap: list[int]) -> list[Point]:
        active = [i for i in idxs if heatmap[i] > 0]
        pool = active or idxs
        best = max(heatmap[i] for i in pool)
        return [_POINTS[i // 10][i % 10] for i in pool if heatmap[i] == best]

    def _target_shots(self, grid: list[int], heatmap: list[int], hits: list[Point]) -> list[Point]:
        hit_idxs = {pt.y * 10 + pt.x for pt in hits}
        line_idxs: list[int] = []

        for idx in hit_idxs:
            hx, hy = idx % 10, idx // 10
            for dx, dy in _DIRS:
                nx, ny = hx + dx, hy + dy
                if 0 <= nx < 10 and 0 <= ny < 10 and (ny * 10 + nx) in hit_idxs:
                    for sx, sy in ((dx, dy), (-dx, -dy)):
                        cx, cy = hx + sx, hy + sy
                        while 0 <= cx < 10 and 0 <= cy < 10:
                            c_idx = cy * 10 + cx
                            if grid[c_idx] == 0:
                                if c_idx not in line_idxs:
                                    line_idxs.append(c_idx)
                                break
                            if grid[c_idx] == 1:
                                cx, cy = cx + sx, cy + sy
                                continue
                            break

        if line_idxs:
            return self._pick_best(line_idxs, heatmap)

        adj_idxs = [nb for idx in hit_idxs for nb in _ORTHO_IDX[idx] if grid[nb] == 0]
        return self._pick_best(list(dict.fromkeys(adj_idxs)), heatmap) if adj_idxs else []

    def choose_shot(self, view: PlayerView) -> Point:
        unknown = view.unknown_points()
        if not unknown:
            raise RuntimeError("No unknown points left to shoot")

        hits = view.points_of(CellState.HIT)
        remaining = list(view.remaining_ships) if view.remaining_ships else list(SHIP_LENGTHS)
        grid, heatmap = self._build_state_and_heatmap(view, remaining, hits)

        if hits:
            target_pool = self._target_shots(grid, heatmap, hits)
            if target_pool:
                return self.rng.choice(target_pool)

        base = [pt for pt in unknown if grid[pt.y * 10 + pt.x] == 0] or unknown
        min_len = min(remaining) if remaining else 1
        if min_len > 1:
            parity_pool = [pt for pt in base if (pt.x + pt.y) % min_len == 0]
            if parity_pool and max(heatmap[pt.y * 10 + pt.x] for pt in parity_pool) > 0:
                best_p = max(heatmap[pt.y * 10 + pt.x] for pt in parity_pool)
                return self.rng.choice([pt for pt in parity_pool if heatmap[pt.y * 10 + pt.x] == best_p])

        best = max(heatmap[pt.y * 10 + pt.x] for pt in base)
        return self.rng.choice([pt for pt in base if heatmap[pt.y * 10 + pt.x] == best])