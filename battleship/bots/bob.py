from ..map import Map, Point
from ..player import Bot, PlayerView, CellState
from ..ship import random_placement
from battleship.ship import random_placement, validate_fleet

class Bob(Bot):
    def place_ships(self, board: Map) -> list[list[Point]]:
        coordinates = [
            [(4, 2), (5, 2), (6, 2), (7, 2)],
            [(7, 5), (7, 6), (7, 7)],
            [(9, 2), (9, 3), (9, 4)],
            [(1, 7), (1, 8)],
            [(3, 7), (3, 8)],
            [(1, 3), (1, 4)],
            [(1, 0)],
            [(5, 8)],
            [(9, 0)],
            [(7, 0)],
        ]

        if board.width != 10 or board.height != 10:
            return random_placement(board, self.rng)
        return [
            [board.point(x, y) for x, y in ship]
            for ship in coordinates
        ]

    def _get_hit_groups(self, view: PlayerView) -> list[set[Point]]:
        hits = set(view.points_of(CellState.HIT))
        groups = []
        while hits:
            start = hits.pop()
            group = {start}
            stack = [start]
            while stack:
                current = stack.pop()
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    neighbour = view.board.point(
                        current.x + dx,
                        current.y + dy
                    )
                    if neighbour in hits:
                        hits.remove(neighbour)
                        group.add(neighbour)
                        stack.append(neighbour)
            groups.append(group)
        return groups

    def _get_forbidden(self, view: PlayerView) -> set[Point]:
        forbidden = set()
        for sunk in view.points_of(CellState.SUNK):
            forbidden.add(sunk)
            forbidden.update(view.board.neighbours(sunk))
        return forbidden

    def _get_placements(
        self,
        view: PlayerView,
        length: int,
        forbidden: set[Point],
        required_hits: set[Point] | None = None,
        all_hits: set[Point] | None = None
    ) -> list[list[Point]]:
        placements = []
        if required_hits is None:
            required_hits = set()
        if all_hits is None:
            all_hits = set()
        for horizontal in (True, False):
            max_x = (
                view.board.width - length + 1
                if horizontal else view.board.width
            )
            max_y = (
                view.board.height
                if horizontal else view.board.height - length + 1
            )
            for x in range(max_x):
                for y in range(max_y):
                    placement = []
                    for i in range(length):
                        px = x + i if horizontal else x
                        py = y if horizontal else y + i
                        point = view.board.point(px, py)
                        placement.append(point)
                    placement_set = set(placement)
                    if not required_hits.issubset(placement_set):
                        continue
                    if placement_set & forbidden:
                        continue
                    if any(
                        view.state(point) is CellState.MISS
                        for point in placement
                    ):
                        continue
                    invalid = False
                    for hit in all_hits - required_hits:
                        if hit in placement_set:
                            invalid = True
                            break
                        neighbours = set(view.board.neighbours(hit))
                        if placement_set & neighbours:
                            invalid = True
                            break
                    if invalid:
                        continue
                    placements.append(placement)
        return placements

    def _choose_target(
        self,
        view: PlayerView,
        groups: list[set[Point]],
        forbidden: set[Point]
    ) -> Point | None:
        all_hits = set(view.points_of(CellState.HIT))
        possible_groups = []
        for group in groups:
            probability = {}
            for length in view.remaining_ships:
                if length < len(group):
                    continue
                placements = self._get_placements(
                    view,
                    length,
                    forbidden,
                    required_hits=group,
                    all_hits=all_hits
                )
                for placement in placements:
                    for point in placement:
                        if view.state(point) is CellState.UNKNOWN:
                            probability[point] = (
                                probability.get(point, 0) + 1
                            )
            if probability:
                possible_groups.append((len(probability), probability))
        if not possible_groups:
            return None

        possible_groups.sort(key=lambda item: item[0])
        probability = possible_groups[0][1]

        best_score = max(probability.values())

        candidates = [
            point
            for point, score in probability.items()
            if score == best_score
        ]

        return self.rng.choice(candidates)

    def _choose_search_shot(
        self,
        view: PlayerView,
        forbidden: set[Point]
    ) -> Point:
        probability = {
            point: 0
            for point in view.unknown_points()
            if point not in forbidden
        }

        for length in view.remaining_ships:
            placements = self._get_placements(
                view,
                length,
                forbidden
            )

            for placement in placements:
                for point in placement:
                    if point in probability:
                        probability[point] += 1

        if not probability:
            return self.rng.choice(view.unknown_points())

        best_score = max(probability.values())

        candidates = [
            point
            for point, score in probability.items()
            if score == best_score
        ]

        if best_score == 0:
            candidates = list(probability)

        return self.rng.choice(candidates)

    def choose_shot(self, view: PlayerView) -> Point:
        unknown = view.unknown_points()

        if not unknown:
            raise RuntimeError("No unknown cells left")

        forbidden = self._get_forbidden(view)

        groups = self._get_hit_groups(view)

        if groups:
            target = self._choose_target(
                view,
                groups,
                forbidden
            )

            if target is not None:
                return target

            targets = []

            for hit in view.points_of(CellState.HIT):
                for neighbour in view.board.neighbours(hit):
                    if (
                        view.state(neighbour) is CellState.UNKNOWN
                        and neighbour not in forbidden
                        and neighbour not in targets
                    ):
                        targets.append(neighbour)

            if targets:
                return self.rng.choice(targets)

        return self._choose_search_shot(view, forbidden)
