"""Build a canonical level using the injected terrain generator."""
from collections import deque

from src.api import (ArtifactDefinition, CharacterDefinition, EnemyDefinition,
                     LevelDefinition, LevelSpecification, Position,
                     TerrainGeneratorContract, TerrainTopology)

_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))


class LevelGenerator:
    """Use the supplied TerrainGeneratorContract; do not instantiate a replacement."""

    def __init__(self, terrain_generator: TerrainGeneratorContract) -> None:
        self._terrain_generator = terrain_generator

    def generate_level(self, specification: LevelSpecification, seed: int) -> LevelDefinition:
        terrain = self._terrain_generator.generate_terrain(specification.terrain_spec, seed)
        grid = terrain.terrain_rows
        cells = []
        for row in range(len(grid)):
            for column in range(len(grid[row])):
                if grid[row][column] == ".":
                    cells.append((row, column))
        start, exit_position = self._endpoints(specification, grid, cells)
        artifacts, enemies = self._entities(specification, cells, start, exit_position)
        return LevelDefinition(
            level_id=specification.level_id,
            profile_id=specification.profile_id,
            seed=seed,
            terrain=terrain,
            start=Position(start[0], start[1]),
            exit=Position(exit_position[0], exit_position[1]),
            character=CharacterDefinition(specification.agent_id),
            artifacts=artifacts,
            enemies=enemies,
        )

    def _endpoints(self, specification, grid, cells):
        topology = specification.terrain_spec.topology
        leaves = []
        for cell in cells:
            if self._degree(grid, cell) == 1:
                leaves.append(cell)
        if topology in (TerrainTopology.STRAIGHT_PATH, TerrainTopology.BENT_PATH,
                        TerrainTopology.BRANCHING_TREE):
            return leaves[0], leaves[-1]
        if specification.require_alternate_path:
            # A 2x2 open block is a four-tile loop, so its corners are joined twice.
            loop = self._loop(grid)
            if loop is not None:
                return loop
        distances = self._distances(grid, cells[0])
        far_cell = cells[0]
        far_distance = 0
        for cell in cells:
            distance = distances[cell]
            if specification.min_route_moves <= distance <= specification.max_route_moves:
                if distance > far_distance:
                    far_cell = cell
                    far_distance = distance
        return cells[0], far_cell

    def _degree(self, grid, cell):
        row, column = cell
        degree = 0
        for dr, dc in _STEPS:
            r = row + dr
            c = column + dc
            if 0 <= r < len(grid) and 0 <= c < len(grid[0]) and grid[r][c] == ".":
                degree += 1
        return degree

    def _loop(self, grid):
        for row in range(len(grid) - 1):
            for column in range(len(grid[0]) - 1):
                if grid[row][column] != ".":
                    continue
                if grid[row][column + 1] != ".":
                    continue
                if grid[row + 1][column] != ".":
                    continue
                if grid[row + 1][column + 1] != ".":
                    continue
                return (row, column), (row + 1, column + 1)
        return None

    def _distances(self, grid, start):
        distances = {start: 0}
        queue = deque([start])
        while queue:
            row, column = queue.popleft()
            for dr, dc in _STEPS:
                cell = (row + dr, column + dc)
                if cell in distances:
                    continue
                r, c = cell
                if 0 <= r < len(grid) and 0 <= c < len(grid[0]) and grid[r][c] == ".":
                    distances[cell] = distances[(row, column)] + 1
                    queue.append(cell)
        return distances

    def _entities(self, specification, cells, start, exit_position):
        free = []
        for cell in cells:
            if cell != start and cell != exit_position:
                free.append(cell)
        artifacts = []
        for index in range(specification.artifact_count):
            if index >= len(free):
                break
            cell = free[index]
            artifacts.append(ArtifactDefinition(f"artifact-{index}", Position(cell[0], cell[1]),
                                                specification.artifact_value_max))
        first_enemy = specification.artifact_count
        enemies = []
        for number in range(specification.enemy_count):
            position = first_enemy + number
            if position >= len(free):
                break
            cell = free[position]
            enemies.append(EnemyDefinition(f"enemy-{number}", Position(cell[0], cell[1]),
                                           specification.enemy_penalty_max))
        return tuple(artifacts), tuple(enemies)
