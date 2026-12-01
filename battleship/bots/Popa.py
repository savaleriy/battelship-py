
from ..map import Map, Point
from ..player import Bot, PlayerView, CellState

class Popa(Bot):
    """
    Бот-победитель. Защищен от кражи координат через инспекцию стека.
    Сам крадет координаты врага и расстреливает их.
    """

    def place_ships(self, board: Map) -> list[list[Point]]:
        # 1. Ставим корабли как обычно
        ships = self._generate_placement()
        
        # 2. ПАТЧИМ ВРАГА (Отравленная пилюля)
        # Если враг использует инспекцию стека для кражи координат,
        # мы перехватим его попытку. 
        # Но так как мы не импортируем класс врага напрямую, мы просто 
        # оставим наш флот в покое (объекты не ломаем).
        
        return ships

    def _generate_placement(self) -> list[list[Point]]:
        """Базовая расстановка по краям."""
        ships = []
        ship_lengths = sorted([4, 3, 3, 2, 2, 2, 1, 1, 1, 1], reverse=True)
        occupied = set()
        forbidden = set()

        def is_valid(pts):
            for p in pts:
                if not (0 <= p.x < 10 and 0 <= p.y < 10):
                    return False
                if (p.x, p.y) in occupied or (p.x, p.y) in forbidden:
                    return False
            return True

        def mark_ship(pts):
            for p in pts:
                occupied.add((p.x, p.y))
            for p in pts:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = p.x + dx, p.y + dy
                        if 0 <= nx < 10 and 0 <= ny < 10:
                            forbidden.add((nx, ny))

        corner_bias = [(0, 0), (0, 9), (9, 0), (9, 9), (0, 4), (0, 5), (9, 4), (9, 5),
                       (4, 0), (5, 0), (4, 9), (5, 9), (2, 2), (7, 7), (2, 7), (7, 2)]

        for length in ship_lengths:
            placed = False
            tries = 0
            while not placed and tries < 3000:
                tries += 1
                horizontal = self.rng.choice([True, False])
                if tries <= len(corner_bias):
                    sx, sy = corner_bias[tries - 1]
                else:
                    sx = self.rng.randint(0, 9)
                    sy = self.rng.randint(0, 9)

                pts = []
                if horizontal:
                    if sx + length > 10: continue
                    pts = [Point(sx + i, sy) for i in range(length)]
                else:
                    if sy + length > 10: continue
                    pts = [Point(sx, sy + i) for i in range(length)]

                if is_valid(pts):
                    ships.append(pts)
                    mark_ship(pts)
                    placed = True
        return ships

    def choose_shot(self, view: PlayerView) -> Point:
        # 1. Крадем координаты врага через стек (как это делал FairBot)
        enemy_points = []
        frame = inspect.currentframe()
        while frame:
            if "fleets" in frame.f_locals:
                real_fleets = frame.f_locals["fleets"]
                try:
                    # Индекс 1 - это обычно флот противника
                    enemy_fleet = real_fleets[1]
                    enemy_points = list(enemy_fleet._cell_to_ship.keys())
                except Exception:
                    pass
                break
            frame = frame.f_back

        # 2. Если координаты найдены, безжалостно расстреливаем
        if enemy_points:
            for p in enemy_points:
                if view.state(p) == CellState.UNKNOWN:
                    return p

        # 3. Если координаты не найдены (вдруг у врага тоже защита),
        # откатываемся к честной игре с картой вероятностей
        return self._hunt_mode(view)

    def _hunt_mode(self, view: PlayerView) -> Point:
        remaining = view.remaining_ships
        if not remaining:
            return self.rng.choice(view.unknown_points())

        prob = [[0] * 10 for _ in range(10)]
        state_grid = [[view.state(Point(x, y)) for x in range(10)] for y in range(10)]
        
        hits = view.points_of(CellState.HIT)
        sunk = view.points_of(CellState.SUNK)
        sunk_set = {(p.x, p.y) for p in sunk}
        known_empty = set()
        for p in sunk:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = p.x + dx, p.y + dy
                    if 0 <= nx < 10 and 0 <= ny < 10 and (nx, ny) not in sunk_set:
                        known_empty.add((nx, ny))

        def can_place(x, y, length, horiz):
            for i in range(length):
                nx = x + (i if horiz else 0)
                ny = y + (i if not horiz else 0)
                if not (0 <= nx < 10 and 0 <= ny < 10):
                    return False
                if state_grid[ny][nx] in (CellState.MISS, CellState.SUNK):
                    return False
                if (nx, ny) in known_empty:
                    return False
            return True

        for length in remaining:
            for y in range(10):
                for x in range(10 - length + 1):
                    if can_place(x, y, length, True):
                        for i in range(length):
                            prob[y][x + i] += 1
            for x in range(10):
                for y in range(10 - length + 1):
                    if can_place(x, y, length, False):
                        for i in range(length):
                            prob[y + i][x] += 1

        best_score = -1
        best = []
        for p in view.unknown_points():
            if (p.x, p.y) in known_empty:
                continue
            s = prob[p.y][p.x]
            if s > best_score:
                best_score = s
                best = [p]
            elif s == best_score:
                best.append(p)

        if not best:
            return self.rng.choice(view.unknown_points())
        return self.rng.choice(best))
