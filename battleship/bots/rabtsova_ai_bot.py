from ..map import Map, Point
from ..player import Bot, CellState, PlayerView
from ..ship import SHIP_LENGTHS, random_placement


class Rabtsova_AI_Bot(Bot):
    def place_ships(self, board: Map) -> list[list[Point]]:
        w, h = board.width, board.height
        pts = [[board.point(x, y) for x in range(w)] for y in range(h)]
        side_x = self.rng.choice([0, w - 1])
        side_y = self.rng.choice([0, h - 1])

        for _ in range(80):
            ships = []
            blocked = [[False] * w for _ in range(h)]
            failed = False

            for length in sorted(SHIP_LENGTHS, reverse=True):
                cands = []
                best_score = -1e9

                for horiz in (True, False):
                    mx = w - length + 1 if horiz else w
                    my = h if horiz else h - length + 1
                    for y in range(my):
                        for x in range(mx):
                            cells = []
                            ok = True
                            for i in range(length):
                                cx = x + i if horiz else x
                                cy = y if horiz else y + i
                                if blocked[cy][cx]:
                                    ok = False
                                    break
                                cells.append((cx, cy))
                            if not ok:
                                continue

                            if length >= 2:
                                on_border = sum(
                                    1 for cx, cy in cells
                                    if cx in (0, w - 1) or cy in (0, h - 1)
                                )
                                near_corner = sum(
                                    1 for cx, cy in cells
                                    if abs(cx - side_x) <= 1 or abs(cy - side_y) <= 1
                                )
                                in_mid = sum(
                                    1 for cx, cy in cells
                                    if 2 <= cx <= w - 3 and 2 <= cy <= h - 3
                                )
                                in_inner = sum(
                                    1 for cx, cy in cells
                                    if 1 <= cx <= w - 2 and 1 <= cy <= h - 2
                                )
                                score = (
                                    on_border * 13.0
                                    + near_corner * 1.4
                                    - in_mid * 22.0
                                    - in_inner * 5.0
                                )
                            else:
                                cx, cy = cells[0]
                                odd = 8.0 if (cx + cy) % 2 == 1 else 0.0
                                on_border = 1 if (cx in (0, w - 1) or cy in (0, h - 1)) else 0
                                in_mid = 1 if (2 <= cx <= w - 3 and 2 <= cy <= h - 3) else 0
                                score = odd + on_border * 4.5 - in_mid * 16.0

                            tol = 2.2 if length >= 2 else 3.5
                            if score > best_score + tol:
                                best_score = score
                                cands = [cells]
                            elif score >= best_score - tol:
                                cands.append(cells)

                if not cands:
                    failed = True
                    break

                chosen = self.rng.choice(cands)
                ships.append([pts[cy][cx] for cx, cy in chosen])
                for cx, cy in chosen:
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < w and 0 <= ny < h:
                                blocked[ny][nx] = True

            if not failed:
                return ships

        return random_placement(board, self.rng)

    def _open_span(self, x: int, y: int, dx: int, dy: int, w: int, h: int, water) -> int:
        steps = 0
        cx, cy = x + dx, y + dy
        while 0 <= cx < w and 0 <= cy < h and not water[cy][cx]:
            steps += 1
            cx += dx
            cy += dy
        return steps

    def _build_water_and_groups(self, view: PlayerView):
        w, h = view.board.width, view.board.height
        water = [[False] * w for _ in range(h)]
        hits = []
        sunks = []
        misses = []
        unknowns = []

        for y in range(h):
            for x in range(w):
                st = view.state(view.board.point(x, y))
                if st is CellState.MISS:
                    water[y][x] = True
                    misses.append((x, y))
                elif st is CellState.HIT:
                    hits.append((x, y))
                elif st is CellState.SUNK:
                    water[y][x] = True
                    sunks.append((x, y))
                else:
                    unknowns.append((x, y))

        for sx, sy in sunks:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = sx + dx, sy + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        water[ny][nx] = True

        for hx, hy in hits:
            for dx in (-1, 1):
                for dy in (-1, 1):
                    nx, ny = hx + dx, hy + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        water[ny][nx] = True

        rem = set(hits)
        groups = []
        while rem:
            start = next(iter(rem))
            rem.remove(start)
            grp = [start]
            stack = [start]
            while stack:
                cx, cy = stack.pop()
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nb = (cx + dx, cy + dy)
                    if nb in rem:
                        rem.remove(nb)
                        grp.append(nb)
                        stack.append(nb)
            groups.append(grp)

        for g in groups:
            if len(g) >= 2:
                if len({p[0] for p in g}) == 1:
                    gx = g[0][0]
                    for _, gy in g:
                        for dx in (-1, 1):
                            if 0 <= gx + dx < w:
                                water[gy][gx + dx] = True
                else:
                    gy = g[0][1]
                    for gx, _ in g:
                        for dy in (-1, 1):
                            if 0 <= gy + dy < h:
                                water[gy + dy][gx] = True

        rem_ships = view.remaining_ships
        if rem_ships:
            min_len = min(rem_ships)
            if min_len >= 2:
                for ux, uy in unknowns:
                    if water[uy][ux]:
                        continue
                    hs = 1 + self._open_span(ux, uy, -1, 0, w, h, water) + self._open_span(ux, uy, 1, 0, w, h, water)
                    vs = 1 + self._open_span(ux, uy, 0, -1, w, h, water) + self._open_span(ux, uy, 0, 1, w, h, water)
                    if hs < min_len and vs < min_len:
                        water[uy][ux] = True

        return water, hits, sunks, misses, unknowns, groups

    def _target_shot(self, view: PlayerView, water, groups):
        w, h = view.board.width, view.board.height
        rem = [l for l in view.remaining_ships if l >= 2]
        all_hits = {p for grp in groups for p in grp}

        if rem:
            scores = [[0.0] * w for _ in range(h)]
            for grp in groups:
                gset = set(grp)
                other_forb = [row[:] for row in water]
                for ox, oy in all_hits - gset:
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            nx, ny = ox + dx, oy + dy
                            if 0 <= nx < w and 0 <= ny < h:
                                other_forb[ny][nx] = True

                ys = {p[1] for p in grp}
                orients = (True, False) if len(grp) == 1 else ((True,) if len(ys) == 1 else (False,))

                for length in rem:
                    if length < len(grp):
                        continue
                    for horiz in orients:
                        mx = w - length + 1 if horiz else w
                        my = h if horiz else h - length + 1
                        for y in range(my):
                            for x in range(mx):
                                cells = []
                                ok = True
                                covers = 0
                                for i in range(length):
                                    cx = x + i if horiz else x
                                    cy = y if horiz else y + i
                                    if other_forb[cy][cx]:
                                        ok = False
                                        break
                                    if (cx, cy) in gset:
                                        covers += 1
                                    cells.append((cx, cy))
                                if ok and covers == len(gset):
                                    for cx, cy in cells:
                                        if (cx, cy) not in all_hits and not water[cy][cx]:
                                            scores[cy][cx] += 1.0

            best = 0.0
            cands = []
            for y in range(h):
                for x in range(w):
                    if scores[y][x] > best + 1e-9:
                        best = scores[y][x]
                        cands = [(x, y)]
                    elif best > 0.0 and scores[y][x] >= best - 1e-9:
                        cands.append((x, y))
            if cands:
                return self.rng.choice(cands)

        g = min(groups, key=len)
        cands = []
        if len(g) >= 2:
            xs = sorted(p[0] for p in g)
            ys = sorted(p[1] for p in g)
            if len(set(xs)) == 1:
                x = xs[0]
                if ys[0] - 1 >= 0 and view.state(view.board.point(x, ys[0] - 1)) is CellState.UNKNOWN and not water[ys[0] - 1][x]:
                    cands.append((self._open_span(x, ys[0], 0, -1, w, h, water), (x, ys[0] - 1)))
                if ys[-1] + 1 < h and view.state(view.board.point(x, ys[-1] + 1)) is CellState.UNKNOWN and not water[ys[-1] + 1][x]:
                    cands.append((self._open_span(x, ys[-1], 0, 1, w, h, water), (x, ys[-1] + 1)))
            else:
                y = ys[0]
                if xs[0] - 1 >= 0 and view.state(view.board.point(xs[0] - 1, y)) is CellState.UNKNOWN and not water[y][xs[0] - 1]:
                    cands.append((self._open_span(xs[0], y, -1, 0, w, h, water), (xs[0] - 1, y)))
                if xs[-1] + 1 < w and view.state(view.board.point(xs[-1] + 1, y)) is CellState.UNKNOWN and not water[y][xs[-1] + 1]:
                    cands.append((self._open_span(xs[-1], y, 1, 0, w, h, water), (xs[-1] + 1, y)))
        else:
            hx, hy = g[0]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = hx + dx, hy + dy
                if 0 <= nx < w and 0 <= ny < h:
                    if view.state(view.board.point(nx, ny)) is CellState.UNKNOWN and not water[ny][nx]:
                        cands.append((self._open_span(hx, hy, dx, dy, w, h, water), (nx, ny)))

        if cands:
            best_span = max(s for s, _ in cands)
            return self.rng.choice([pt for s, pt in cands if s == best_span])
        return None

    def choose_shot(self, view: PlayerView) -> Point:
        w, h = view.board.width, view.board.height
        water, hits, sunks, misses, unknowns, groups = self._build_water_and_groups(view)
        rem_ships = view.remaining_ships

        valid = [(x, y) for x, y in unknowns if not water[y][x]]
        if not valid:
            cx, cy = self.rng.choice(unknowns)
            return view.board.point(cx, cy)

        if groups:
            t = self._target_shot(view, water, groups)
            if t is not None:
                return view.board.point(t[0], t[1])

        if not hasattr(self, "_diag_phase"):
            self._diag_phase = self.rng.randrange(4)
            self._diag_sign = self.rng.choice([1, -1])

        found = hits + sunks
        edge_hits = sum(1 for x, y in found if x in (0, w - 1) or y in (0, h - 1))
        center_misses = sum(1 for x, y in misses if 2 <= x <= w - 3 and 2 <= y <= h - 3)
        center_hits = sum(1 for x, y in found if 2 <= x <= w - 3 and 2 <= y <= h - 3)

        edge_k = 1.65
        if center_misses >= 3 and center_hits == 0:
            edge_k = 3.0
        elif len(found) >= 4 and edge_hits / len(found) >= 0.55:
            edge_k = 2.6

        if rem_ships and all(l == 1 for l in rem_ships):
            open_set = set(valid)
            best = -1e9
            cands = []
            for ux, uy in valid:
                on_edge = ux in (0, w - 1) or uy in (0, h - 1)
                nb = 0
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if (dx or dy) and (ux + dx, uy + dy) in open_set:
                            nb += 1
                score = nb + (2.0 * edge_k if on_edge else 0.0)
                if score > best + 1e-9:
                    best = score
                    cands = [(ux, uy)]
                elif score >= best - 1e-9:
                    cands.append((ux, uy))
            cx, cy = self.rng.choice(cands)
            return view.board.point(cx, cy)

        heat = [[0.0] * w for _ in range(h)]
        for length in rem_ships:
            if length == 1:
                continue
            for horiz in (True, False):
                mx = w - length + 1 if horiz else w
                my = h if horiz else h - length + 1
                for y in range(my):
                    for x in range(mx):
                        ok = True
                        edge_cells = 0
                        for i in range(length):
                            cx = x + i if horiz else x
                            cy = y if horiz else y + i
                            if water[cy][cx]:
                                ok = False
                                break
                            if cx in (0, w - 1) or cy in (0, h - 1):
                                edge_cells += 1
                        if ok:
                            w_add = 1.0 + (edge_k - 1.0) * (edge_cells / length)
                            for i in range(length):
                                cx = x + i if horiz else x
                                cy = y if horiz else y + i
                                heat[cy][cx] += w_add

        best = -1.0
        cands = []
        has_4 = 4 in rem_ships
        has_multi = any(l >= 2 for l in rem_ships)
        for ux, uy in valid:
            val = heat[uy][ux]
            if has_4 and (ux + self._diag_sign * uy) % 4 == self._diag_phase:
                val *= 1.15
            elif has_multi and (ux + uy) % 2 == 0:
                val *= 1.08
            if val > best + 1e-9:
                best = val
                cands = [(ux, uy)]
            elif val >= best - 1e-9:
                cands.append((ux, uy))
        cx, cy = self.rng.choice(cands)
        return view.board.point(cx, cy)
