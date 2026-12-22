from ..map import Map, Point
from ..player import Bot, CellState, PlayerView
from ..ship import SHIP_LENGTHS


class Namdakov_Bot(Bot):
    """
    Бот для игры в Морской бой.
    Стратегия:
    - Расстановка: крупные корабли вдоль границ поля, мелкие — во внутренней зоне.
    - Стрельба: вероятностная модель (Probability Density) с учётом ореолов
      потопленных кораблей и приоритетным добиванием по оси попаданий.
    """

    BOARD_SIZE = 10

    def place_ships(self, board: Map) -> list[list[Point]]:
        """Расставляет флот на поле с соблюдением буферной зоны вокруг кораблей."""
        placed_ships: list[list[Point]] = []
        blocked_cells: set[Point] = set()

        edge_cells = [
            Point(x, y)
            for x in range(self.BOARD_SIZE)
            for y in range(self.BOARD_SIZE)
            if x in (0, self.BOARD_SIZE - 1) or y in (0, self.BOARD_SIZE - 1)
        ]
        inner_cells = [
            Point(x, y)
            for x in range(1, self.BOARD_SIZE - 1)
            for y in range(1, self.BOARD_SIZE - 1)
        ]

        for length in SHIP_LENGTHS:
            # Крупные корабли (3 и 4 палубы) предпочитаем ставить вдоль краёв поля,
            # чтобы снизить вероятность их быстрого обнаружения в центре.
            preferred_starts = edge_cells if length >= 3 else inner_cells
            fallback_starts = inner_cells if length >= 3 else edge_cells

            candidates = self._find_valid_placements(length, preferred_starts, blocked_cells)
            if not candidates:
                candidates = self._find_valid_placements(length, fallback_starts, blocked_cells)
            if not candidates:
                all_cells = [
                    Point(x, y)
                    for x in range(self.BOARD_SIZE)
                    for y in range(self.BOARD_SIZE)
                ]
                candidates = self._find_valid_placements(length, all_cells, blocked_cells)

            chosen_ship = self.rng.choice(candidates)
            placed_ships.append(chosen_ship)
            blocked_cells.update(self._get_ship_halo(chosen_ship))

        return placed_ships

    def choose_shot(self, view: PlayerView) -> Point:
        """Выбирает следующую клетку для выстрела на основе тепловой карты вероятностей."""
        unknown_cells = set(view.unknown_points())
        hit_cells = set(view.points_of(CellState.HIT))
        forbidden_cells = self._get_forbidden_cells(view, hit_cells)

        heatmap: dict[Point, int] = {cell: 0 for cell in unknown_cells}

        if hit_cells:
            self._fill_target_heatmap(heatmap, view.remaining_ships, hit_cells, forbidden_cells)

        # Если раненых кораблей нет или подходящих размещений не найдено, переходим в режим разведки
        if not hit_cells or max(heatmap.values(), default=0) == 0:
            self._fill_hunt_heatmap(heatmap, view.remaining_ships, forbidden_cells)

        max_weight = max(heatmap.values())
        best_cells = [cell for cell, weight in heatmap.items() if weight == max_weight]
        return self.rng.choice(best_cells)

    def _find_valid_placements(
        self,
        length: int,
        start_cells: list[Point],
        blocked_cells: set[Point],
    ) -> list[list[Point]]:
        """Возвращает все допустимые горизонтальные и вертикальные позиции корабля."""
        valid_placements: list[list[Point]] = []
        directions = ((1, 0), (0, 1)) if length > 1 else ((1, 0),)

        for start in start_cells:
            for dx, dy in directions:
                ship = [Point(start.x + i * dx, start.y + i * dy) for i in range(length)]
                if all(self._is_inside_board(p) and p not in blocked_cells for p in ship):
                    valid_placements.append(ship)

        return valid_placements

    def _get_forbidden_cells(self, view: PlayerView, hit_cells: set[Point]) -> set[Point]:
        """Собирает множество клеток, в которых гарантированно не может быть палуб."""
        forbidden = set(view.points_of(CellState.MISS))
        sunk_cells = view.points_of(CellState.SUNK)

        # Вокруг любого потопленного корабля есть свободная рамка в 1 клетку
        forbidden.update(self._get_ship_halo(sunk_cells))

        # Корабли линейны и не касаются углами, поэтому диагонали от раненых палуб всегда пусты
        for hit in hit_cells:
            for dx in (-1, 1):
                for dy in (-1, 1):
                    diag = Point(hit.x + dx, hit.y + dy)
                    if self._is_inside_board(diag):
                        forbidden.add(diag)

        return forbidden

    def _fill_target_heatmap(
        self,
        heatmap: dict[Point, int],
        remaining_ships: list[int],
        hit_cells: set[Point],
        forbidden_cells: set[Point],
    ) -> None:
        """Режим добивания: оценивает варианты размещения кораблей через раненые палубы."""
        for length in remaining_ships:
            for ship in self._iter_all_placements(length):
                if any(cell in forbidden_cells for cell in ship):
                    continue

                matched_hits = sum(1 for cell in ship if cell in hit_cells)
                if matched_hits > 0:
                    # Квадратичный/экспоненциальный бонус за совпадение с несколькими палубами
                    # позволяет сразу определить направление (ось) раненого корабля
                    weight = 100 ** matched_hits
                    for cell in ship:
                        if cell in heatmap:
                            heatmap[cell] += weight

    def _fill_hunt_heatmap(
        self,
        heatmap: dict[Point, int],
        remaining_ships: list[int],
        forbidden_cells: set[Point],
    ) -> None:
        """Режим разведки: считает количество возможных размещений через каждую клетку."""
        for length in remaining_ships:
            for ship in self._iter_all_placements(length):
                if any(cell in forbidden_cells for cell in ship):
                    continue

                for cell in ship:
                    if cell in heatmap:
                        heatmap[cell] += 1

    def _iter_all_placements(self, length: int):
        """Генерирует все возможные позиции корабля заданной длины в пределах поля."""
        directions = ((1, 0), (0, 1)) if length > 1 else ((1, 0),)
        for x in range(self.BOARD_SIZE):
            for y in range(self.BOARD_SIZE):
                for dx, dy in directions:
                    end_x = x + (length - 1) * dx
                    end_y = y + (length - 1) * dy
                    if end_x < self.BOARD_SIZE and end_y < self.BOARD_SIZE:
                        yield [Point(x + i * dx, y + i * dy) for i in range(length)]

    def _get_ship_halo(self, cells: list[Point] | set[Point]) -> set[Point]:
        """Возвращает сами клетки корабля и все соседние клетки (включая диагональные)."""
        halo: set[Point] = set()
        for cell in cells:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    neighbor = Point(cell.x + dx, cell.y + dy)
                    if self._is_inside_board(neighbor):
                        halo.add(neighbor)
        return halo

    def _is_inside_board(self, point: Point) -> bool:
        """Проверяет, что координаты точки находятся в пределах поля 10x10."""
        return 0 <= point.x < self.BOARD_SIZE and 0 <= point.y < self.BOARD_SIZE

