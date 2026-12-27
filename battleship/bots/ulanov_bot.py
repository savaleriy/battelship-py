from ..map import Map, Point
from ..player import Bot, CellState, PlayerView
from ..ship import random_placement

class Ulanov_bot(Bot):

    def place_ships(self, board: Map) -> list[list[Point]]:
        return random_placement(board, self.rng)

    def choose_shot(self, view: PlayerView) -> Point:
        water = set()
        for sunk in view.points_of(CellState.SUNK):
            for point in view.board.neighbours(sunk):
                water.add(point)

        free_cells = []
        for point in view.unknown_points():
            if point not in water:
                free_cells.append(point)

        hits = view.points_of(CellState.HIT)
        if len(hits) > 0:
            targets = [] 

            if len(hits) == 1:
                hit = hits[0]
                for point in view.board.neighbours(hit):
                    if (point.x == hit.x or point.y == hit.y) and point in free_cells:
                        targets.append(point)

            elif len(hits) >= 2:
                for hit in hits:
                    for point in view.board.neighbours(hit):
                        if hits[0].x == hits[1].x and point.x == hit.x:
                            if point in free_cells and point not in targets:
                                targets.append(point)
                        elif hits[0].y == hits[1].y and point.y == hit.y:
                            if point in free_cells and point not in targets:
                                targets.append(point)

            if len(targets) > 0:
                return self.rng.choice(targets)

        if len(hits) == 0:
            max_ship = max(view.remaining_ships)
            if max_ship >= 2:
                chess_cells = []
                for cell in free_cells:
                    if (cell.x + cell.y) % 2 == 0:
                        chess_cells.append(cell)
                if chess_cells:
                    return self.rng.choice(chess_cells)
            return self.rng.choice(free_cells)

        return self.rng.choice(free_cells)

        