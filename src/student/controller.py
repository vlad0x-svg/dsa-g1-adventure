"""Select one public action from each immutable world observation."""
import heapq

from src.api import WorldAction, WorldActionType, WorldSnapshot

_STEPS = (
    (WorldActionType.MOVE_NORTH, -1, 0),
    (WorldActionType.MOVE_SOUTH, 1, 0),
    (WorldActionType.MOVE_WEST, 0, -1),
    (WorldActionType.MOVE_EAST, 0, 1),
)


class AgentController:
    """A new controller is constructed for each run; arrival still needs EXIT."""

    def __init__(self) -> None:
        pass

    def choose_action(self, state: WorldSnapshot, agent_id: str) -> WorldAction:
        here = (state.agent_position.row, state.agent_position.column)
        goal = (state.exit_position.row, state.exit_position.column)
        if here == goal:
            return WorldAction(WorldActionType.EXIT)
        action, arrival = self._search(state)
        if action is None:
            if WorldActionType.WAIT in state.allowed_actions:
                return WorldAction.wait()
            return WorldAction(WorldActionType.MOVE_NORTH)
        collect = self._collect_here(state, here, arrival)
        if collect is not None:
            return collect
        return action

    def _collect_here(self, state, here, arrival):
        if WorldActionType.COLLECT not in state.allowed_actions:
            return None
        # Keep one turn in reserve for the EXIT after any collection.
        if arrival + 1 >= state.max_turns:
            return None
        if state.deadline_turn is not None and arrival + 1 >= state.deadline_turn:
            return None
        if self._blocked(self._patrols(state), here, state.turn + 1):
            return None
        for artifact in state.level.artifacts:
            if artifact.artifact_id in state.collected_artifact_ids:
                continue
            if (artifact.position.row, artifact.position.column) != here:
                continue
            # A pickup only pays off when its value beats the deduction rate.
            if artifact.value <= state.deduction_rate:
                continue
            return WorldAction(WorldActionType.COLLECT, target_id=artifact.artifact_id)
        return None

    def _search(self, state):
        rows = state.terrain.terrain_rows
        start = (state.agent_position.row, state.agent_position.column)
        goal = (state.exit_position.row, state.exit_position.column)
        patrols = self._patrols(state)
        statics = self._statics(state)

        # Number each static enemy; "defeated" is the sorted tuple of those numbers.
        defeated = []
        for index, (enemy_id, spot, penalty) in enumerate(statics):
            if enemy_id in state.defeated_enemy_ids:
                defeated.append(index)
        defeated = tuple(defeated)

        best = {(start, defeated, state.turn): 0}
        first_action = {}
        heap = [(0, start, defeated, state.turn)]
        while heap:
            weight, cell, defeated, turn = heapq.heappop(heap)
            if best[(cell, defeated, turn)] != weight:
                continue
            if cell == goal:
                return first_action[(cell, defeated, turn)], turn
            next_turn = turn + 1
            if next_turn >= state.max_turns:
                continue
            if state.deadline_turn is not None and next_turn >= state.deadline_turn:
                continue
            for kind, dr, dc in _STEPS:
                target = (cell[0] + dr, cell[1] + dc)
                if not self._open(rows, target):
                    continue
                if self._enemy_at(statics, defeated, target):
                    continue
                # Patrols move after every action, so check this turn and the next one.
                if self._blocked(patrols, target, turn):
                    continue
                if self._blocked(patrols, target, next_turn):
                    continue
                move = WorldAction(kind)
                self._consider(best, first_action, heap, (cell, defeated, turn),
                               (target, defeated, next_turn), move, weight, 0)
            # A patrol may land on this tile, so neither waiting nor fighting is legal.
            if self._blocked(patrols, cell, next_turn):
                continue
            if WorldActionType.WAIT in state.allowed_actions:
                wait = WorldAction.wait()
                self._consider(best, first_action, heap, (cell, defeated, turn),
                               (cell, defeated, next_turn), wait, weight, 0)
            for index, (enemy_id, spot, penalty) in enumerate(statics):
                if index in defeated:
                    continue
                if abs(spot[0] - cell[0]) + abs(spot[1] - cell[1]) != 1:
                    continue
                # Defeating a blocker costs one turn plus its penalty, like the score rule.
                after = self._defeated_after(defeated, index)
                engage = WorldAction(WorldActionType.ENGAGE, target_id=enemy_id)
                self._consider(best, first_action, heap, (cell, defeated, turn),
                               (cell, after, next_turn), engage, weight, penalty)
        return None, None

    def _consider(self, best, first_action, heap, parent, new, action, weight, penalty):
        total = weight + 1 + penalty
        if new in best and best[new] <= total:
            return
        best[new] = total
        if parent in first_action:
            first_action[new] = first_action[parent]
        else:
            first_action[new] = action
        heapq.heappush(heap, (total, new[0], new[1], new[2]))

    def _defeated_after(self, defeated, index):
        updated = list(defeated)
        updated.append(index)
        updated.sort()
        return tuple(updated)

    def _open(self, rows, cell):
        row, column = cell
        return 0 <= row < len(rows) and 0 <= column < len(rows[0]) and rows[row][column] == "."

    def _patrols(self, state):
        result = []
        for patrol in state.level.patrols:
            result.append((patrol.positions, patrol.initial_phase))
        return result

    def _blocked(self, patrols, cell, phase):
        for positions, initial in patrols:
            spot = positions[(initial + phase) % len(positions)]
            if (spot.row, spot.column) == cell:
                return True
        return False

    def _statics(self, state):
        moving = set()
        for patrol in state.level.patrols:
            moving.add(patrol.enemy_id)
        result = []
        for enemy in state.level.enemies:
            if enemy.enemy_id in moving:
                continue
            spot = (enemy.position.row, enemy.position.column)
            result.append((enemy.enemy_id, spot, enemy.encounter_penalty))
        return result

    def _enemy_at(self, statics, defeated, cell):
        for index, (enemy_id, spot, penalty) in enumerate(statics):
            if index not in defeated and spot == cell:
                return True
        return False
