from ..map import Map, Point
from ..player import Bot, PlayerView, CellState
from ..ship import SHIP_LENGTHS


class Boba(Bot):

    def place_ships(self, board: Map) -> list[list[Point]]:
        """Return a random valid fleet, implemented inside this bot."""
        # При неудаче с одним кораблём флот расставляется заново.
        while True:
            # Уже расставленные корабли.
            ships: list[list[Point]] = []
            # Клетки кораблей и их рамка шириной в одну клетку.
            blocked: set[Point] = set()
            # Признак того, что корабль не удалось расставить.
            failed = False
            # Сначала расставляются самые длинные корабли.
            for length in sorted(SHIP_LENGTHS, reverse=True):
                # Попытка расставить корабль данной длины.
                cells = self._place_ship(board, length, blocked)
                # Свободной позиции для корабля нет.
                if cells is None:
                    # Флот помечается как неудачный.
                    failed = True
                    # Расстановка более коротких кораблей прекращается.
                    break
                # Расставленный корабль сохраняется.
                ships.append(cells)
                # Клетки корабля и его рамка помечаются как заблокированные.
                for cell in cells:
                    # Собственная клетка корабля.
                    blocked.add(cell)
                    # Рамка шириной в одну клетку вокруг корабля.
                    blocked.update(board.neighbours(cell))
            # Все корабли расставлены.
            if not failed:
                # Возвращается корректный флот.
                return ships

        # Попытка расставить корабль заданной длины; None, если подходящей позиции нет.

    def _place_ship(
            self, board: Map, length: int, blocked: set[Point]
    ) -> list[Point] | None:
        """Try random positions for one ship without touching blocked cells."""
        # Проверяется не более 1000 случайных позиций.
        for _ in range(1500):
            # Горизонтальная или вертикальная ориентация выбирается равновероятно.
            horizontal = self.rng.randrange(2) == 0
            # Горизонтальный корабль.
            if horizontal:
                # Левый столбец; оставляется место под длину корабля.
                x = self.rng.randrange(board.width - length + 1)
                # Произвольная строка.
                y = self.rng.randrange(board.height)
                # Последовательные клетки вправо.
                cells = [board.point(x + i, y) for i in range(length)]
            # Вертикальный корабль.
            else:
                # Произвольный столбец.
                x = self.rng.randrange(board.width)
                # Верхняя строка; оставляется место под длину корабля.
                y = self.rng.randrange(board.height - length + 1)
                # Последовательные клетки вниз.
                cells = [board.point(x, y + i) for i in range(length)]
            # Позиция корректна, только если все её клетки в пределах поля и свободны.
            if all(cell is not None and cell not in blocked for cell in cells):
                # Возвращаются клетки корабля без проверок на None.
                return [cell for cell in cells if cell is not None]
        # Позиция не найдена; вызывающий код расставляет флот заново.
        return None

    def choose_shot(self, view: PlayerView) -> Point:
        # Отмечаем клетки вокруг потопленных кораблей как воду.
        water = set()
        for sunk in view.points_of(CellState.SUNK):
            water.update(view.board.neighbours(sunk))

        hits = view.points_of(CellState.HIT)
        targets = []

        # Ищем неизвестные клетки рядом с попаданиями.
        for hit in hits:
            direction = None

            # Если два попадания на одной линии, узнаём направление корабля.
            for other in hits:
                if other == hit:
                    continue
                if other.y == hit.y:
                    direction = "horizontal"
                    break
                if other.x == hit.x:
                    direction = "vertical"
                    break

            for point in view.board.neighbours(hit):
                # Когда направление известно, проверяем только его.
                if direction == "horizontal" and point.y != hit.y:
                    continue
                if direction == "vertical" and point.x != hit.x:
                    continue

                # Корабли не могут продолжаться по диагонали.
                if point.x != hit.x and point.y != hit.y:
                    continue

                if point in water:
                    continue

                if view.state(point) is CellState.UNKNOWN and point not in targets:
                    targets.append(point)

        # Сначала добиваем найденный корабль.
        if targets:
            return self.rng.choice(targets)

        # Не стреляем в клетки вокруг уже потопленных кораблей.
        open_cells = [
            point for point in view.unknown_points()
            if point not in water
        ]

        # Если корабль не найден, используем шахматный поиск.
        parity_cells = [
            point for point in open_cells
            if (point.x + point.y) % 2 == 0
        ]

        return self.rng.choice(parity_cells or open_cells or view.unknown_points())
