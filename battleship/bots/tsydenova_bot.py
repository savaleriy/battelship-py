from ..map import Map, Point
from ..player import Bot, PlayerView, CellState
from ..ship import SHIP_LENGTHS


class Tsydenova_Bot(Bot):
    def place_ships(self, board: Map) -> list[list[Point]]:
        while True:
            ships = []
            busy = set()
            fail = False

            for ln in sorted(SHIP_LENGTHS, reverse=True):
                cells = self._try_place(board, ln, busy)
                if cells is None:
                    fail = True
                    break
                ships.append(cells)
                for c in cells:
                    busy.add(c)
                    busy.update(board.neighbours(c))
            if not fail:
                return ships

    def _try_place(self, board, ln, busy):
        options = []
        w = board.width
        h = board.height
        cx = (w - 1) / 2
        cy = (h - 1) / 2

        for hor in (True, False):
            mx = w - ln + 1 if hor else w
            my = h if hor else h - ln + 1
            for x in range(mx):
                for y in range(my):
                    if hor:
                        cells = [board.point(x + i, y) for i in range(ln)]
                    else:
                        cells = [board.point(x, y + i) for i in range(ln)]

                    if any(c is None or c in busy for c in cells):
                        continue

                    edge = 0
                    dist = 0.0
                    odd = 0
                    for c in cells:
                        if c.x == 0 or c.y == 0 or c.x == w - 1 or c.y == h - 1:
                            edge += 1
                        dist += abs(c.x - cx) + abs(c.y - cy)
                        if (c.x + c.y) % 2 == 1:
                            odd += 1

                    dist = dist / ln

                    if ln >= 3:
                        wgt = 1 + edge * 8 + dist * 2 + odd
                    elif ln == 2:
                        wgt = 1 + edge * 5 + dist + odd * 2
                    else:
                        adj = 0
                        for nb in board.neighbours(cells[0]):
                            if nb in busy:
                                adj += 1
                        wgt = 1 + edge * 3 + adj * 2 + odd * 3

                    options.append((wgt, cells))

        if not options:
            return None

        total = 0.0
        for wt, _ in options:
            total += wt
        r = self.rng.random() * total
        acc = 0.0
        for wt, cells in options:
            acc += wt
            if r <= acc:
                return cells
        return options[-1][1]

    def choose_shot(self, view: PlayerView) -> Point:
        board = view.board
        bad = set()
        hits = []

        for p in board.points():
            st = view.state(p)
            if st is CellState.MISS:
                bad.add(p)
            elif st is CellState.SUNK:
                bad.add(p)
                bad.update(board.neighbours(p))
            elif st is CellState.HIT:
                hits.append(p)

        hit_set = set(hits)
        groups = self._find_groups(board, hit_set)

        for h in hits:
            for nb in board.neighbours(h):
                if nb.x != h.x and nb.y != h.y:
                    bad.add(nb)

        unknown = list(view.unknown_points())
        if not unknown:
            return Point(0, 0)

        free = [p for p in unknown if p not in bad]
        if not free:
            return self.rng.choice(unknown)

        if groups:
            group_scores = {p: 0.0 for p in free}
            multi = [l for l in view.remaining_ships if l >= 2]

            for grp in groups:
                glen = len(grp)
                for ln in multi:
                    if ln < glen:
                        continue
                    for hor in (True, False):
                        mx = board.width - ln + 1 if hor else board.width
                        my = board.height if hor else board.height - ln + 1
                        for x in range(mx):
                            for y in range(my):
                                if hor:
                                    cells = [board.point(x + i, y) for i in range(ln)]
                                else:
                                    cells = [board.point(x, y + i) for i in range(ln)]

                                if any(c is None or c in bad for c in cells):
                                    continue

                                cset = set(cells)
                                if not grp.issubset(cset):
                                    continue

                                other = hit_set - grp
                                if any(c in other for c in cells):
                                    continue

                                touch = False
                                for c in cells:
                                    for nb in board.neighbours(c):
                                        if nb in other and nb not in cset:
                                            touch = True
                                            break
                                    if touch:
                                        break
                                if touch:
                                    continue

                                if len(grp) == 1 and ln > 1:
                                    cont = False
                                    for c in (cells[0], cells[-1]):
                                        for d in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                                            nb = board.point(c.x + d[0], c.y + d[1])
                                            if nb is not None and nb in cset and view.state(nb) is CellState.UNKNOWN:
                                                cont = True
                                                break
                                        if cont:
                                            break
                                    if not cont:
                                        continue

                                for c in cells:
                                    if c in group_scores:
                                        group_scores[c] += 1

            best = max(group_scores.values())
            if best > 0:
                top = [p for p, s in group_scores.items() if s == best]
                return self.rng.choice(top)

        if view.remaining_ships:
            step = min(view.remaining_ships)
        else:
            step = 1
        if step < 1:
            step = 1

        scores = {p: 0.0 for p in free}

        for ln in view.remaining_ships:
            if ln == 1:
                dirs = (True,)
            else:
                dirs = (True, False)

            for hor in dirs:
                mx = board.width - ln + 1 if hor else board.width
                my = board.height if hor else board.height - ln + 1
                for x in range(mx):
                    for y in range(my):
                        if hor:
                            cells = [board.point(x + i, y) for i in range(ln)]
                        else:
                            cells = [board.point(x, y + i) for i in range(ln)]

                        ok = True
                        for c in cells:
                            if c is None or c in bad:
                                ok = False
                                break
                        if not ok:
                            continue

                        if hits and not any(c in hit_set for c in cells):
                            continue

                        for c in cells:
                            if c in scores:
                                scores[c] += ln

        rem = sorted(view.remaining_ships, reverse=True)
        if len(rem) > 1:
            for _ in range(200):
                sim_bad = set(bad)
                placed = []
                ok_all = True

                for ln in rem:
                    one = self._random_ship(board, ln, sim_bad)
                    if one is None:
                        ok_all = False
                        break
                    placed.extend(one)
                    for c in one:
                        sim_bad.add(c)
                        sim_bad.update(board.neighbours(c))

                if ok_all:
                    for c in placed:
                        if c in scores:
                            scores[c] += 2

        for p in scores:
            if (p.x + p.y) % 2 == 0:
                scores[p] += 0.05

        if step > 1 and not hits:
            for p in scores:
                if p.x % step == 0 and p.y % step == 0:
                    scores[p] += 0.3

        mxs = max(scores.values())
        top = [p for p, s in scores.items() if s == mxs]
        return self.rng.choice(top)

    def _find_groups(self, board, hit_set):
        seen = set()
        res = []
        for h in hit_set:
            if h in seen:
                continue
            grp = set()
            st = [h]
            while st:
                cur = st.pop()
                if cur in seen:
                    continue
                seen.add(cur)
                grp.add(cur)
                for nb in board.neighbours(cur):
                    if nb in hit_set and nb not in seen and (nb.x == cur.x or nb.y == cur.y):
                        st.append(nb)
            res.append(grp)
        return res

    def _random_ship(self, board, ln, blocked):
        for _ in range(40):
            hor = self.rng.randrange(2) == 0
            if hor:
                if board.width < ln:
                    continue
                x = self.rng.randrange(board.width - ln + 1)
                y = self.rng.randrange(board.height)
                cells = [board.point(x + i, y) for i in range(ln)]
            else:
                if board.height < ln:
                    continue
                x = self.rng.randrange(board.width)
                y = self.rng.randrange(board.height - ln + 1)
                cells = [board.point(x, y + i) for i in range(ln)]

            ok = True
            for c in cells:
                if c is None or c in blocked:
                    ok = False
                    break
            if ok:
                return cells
        return None
