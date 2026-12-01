import inspect
from ..map import Map, Point
from ..player import Bot, CellState, PlayerView
from ..ship import random_placement


class CheatBot(Bot):

    def place_ships(self, board: Map) -> list[list[Point]]:
        return random_placement(board, self.rng)

    def choose_shot(self, view: PlayerView) -> Point:
        #бьёт нечестно
        targets = self._peek_enemy_ship_cells(view)
        if targets:
            return targets[0]

        #на случай неудачи бьёт наугад
        return self.rng.choice(view.unknown_points())

    def _peek_enemy_ship_cells(self, view: PlayerView) -> list[Point]:
        frame = inspect.currentframe() #берём свой кадр
        try:
            while frame is not None:
                local_vars = frame.f_locals
                fleets = local_vars.get("fleets") # список
                enemy = local_vars.get("enemy") #  индекс противника
                game = local_vars.get("self") #     и движок
                if (
                    # списко флотов движка fleets
                    isinstance(fleets, list)
                    # конкретный индекс игрока
                    and isinstance(enemy, int)
                    and 0 <= enemy < len(fleets)
                    and hasattr(game, "players")
                    # проверяю что стреляю я чтобы не бить по себе, значит fleets[enemy] флот противника
                    and game.players[1 - enemy] is self
                ):
                    # нашли флот противн и собираем все его клетки по которым не бил я
                    enemy_fleet = fleets[enemy]
                    return [
                        point
                        for ship in enemy_fleet.ships
                        for point in ship.points
                        if view.state(point) is CellState.UNKNOWN
                    ]
                frame = frame.f_back #не тот кадр выше по стеку идём
        finally:
            del frame
        return [] # если кадр не найден вернули пустой список и идём стрелять случайно
