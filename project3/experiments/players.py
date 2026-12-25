"""Agents compared in the report. All share CustomPlayer's search; only the
heuristic (and, where stated, the opening or depth limit) differs."""
import random
from my_custom_player import CustomPlayer


class RandomOpening:
    """Random first placement, so repeated games between deterministic agents differ."""
    def opening_move(self, state):
        pass  # get_action() has already submitted a random legal move


class MobilityScore:
    """Baseline heuristic from lecture: #my_moves - #opponent_moves."""
    def score(self, board, me, opp):
        return self.count(board & self.reach[me]) - self.count(board & self.reach[opp])


class Territory(RandomOpening, CustomPlayer):
    pass


class Mobility(MobilityScore, RandomOpening, CustomPlayer):
    pass
