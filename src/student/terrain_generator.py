"""Generate canonical terrain deterministically from specification and seed."""
from src.api import Terrain, TerrainGenerationSpec, TerrainTopology


class TerrainGenerator:
    """Keep state local; identical inputs must also agree across fresh instances."""

    def __init__(self) -> None:
        pass

    def generate_terrain(self, specification: TerrainGenerationSpec, seed: int) -> Terrain:
        grid = []
        for row in range(specification.rows):
            line = []
            for column in range(specification.columns):
                line.append("#")
            grid.append(line)
        open_count = specification.max_open_tiles
        topology = specification.topology
        if topology is TerrainTopology.STRAIGHT_PATH:
            cells = self._straight(open_count, specification.columns)
        elif topology is TerrainTopology.BENT_PATH:
            cells = self._bent(open_count, specification.columns)
        elif topology is TerrainTopology.BRANCHING_TREE:
            cells = self._tree(open_count, specification.columns)
        else:
            cells = self._general(specification.rows, specification.columns, open_count)
        for row, column in cells:
            grid[row][column] = "."
        lines = []
        for row in grid:
            lines.append("".join(row))
        return Terrain(tuple(lines))

    def _straight(self, open_count, columns):
        cells = []
        if open_count <= columns:
            for column in range(open_count):
                cells.append((0, column))
        else:
            for row in range(open_count):
                cells.append((row, 0))
        return cells

    def _bent(self, open_count, columns):
        if open_count <= columns + 1:
            cells = []
            for column in range(open_count - 1):
                cells.append((0, column))
            cells.append((1, open_count - 2))
            return cells
        cells = []
        for column in range(columns):
            cells.append((0, column))
        leftwards = True
        while len(cells) < open_count:
            end = cells[-1][1]
            row = cells[-1][0] + 1
            cells.append((row, end))
            row += 1
            cells.append((row, end))
            if leftwards:
                for column in range(end - 1, -1, -1):
                    cells.append((row, column))
            else:
                for column in range(end + 1, columns):
                    cells.append((row, column))
            leftwards = not leftwards
        return cells[:open_count]

    def _tree(self, open_count, columns):
        if open_count <= columns:
            cells = []
            for column in range(open_count - 1):
                cells.append((0, column))
            cells.append((1, (open_count - 2) // 2))
            return cells
        cells = []
        for column in range(columns):
            cells.append((0, column))
        row = 1
        while len(cells) < open_count:
            column = 1
            while column < columns and len(cells) < open_count:
                cells.append((row, column))
                column += 2
            row += 1
        return cells

    def _general(self, row_count, columns, open_count):
        cells = []
        for row in range(row_count):
            for column in range(columns):
                cells.append((row, column))
        return cells[:open_count]
