
import random

from sample_players import DataPlayer


class CustomPlayer(DataPlayer):
    """ Knight's Isolation agent: iterative-deepening alpha-beta (negamax form)
    with a transposition table and a custom "territory" heuristic.

    The search works directly on the integers inside the Isolation state (the
    bitboard and the two token locations) rather than on Isolation objects,
    because building a new state object for every node is far slower.

    Timing: queue.put() raises StopSearch once the move's time limit has
    expired, so the search re-submits its current best move every
    CHECK_INTERVAL nodes. That makes the search stop promptly at whatever time
    limit the caller chose, without the agent having to know the limit.
    """
    CENTER = 57               # middle square of the 11x9 board
    WIN = 10000               # larger than any heuristic value
    CHECK_INTERVAL = 256      # nodes searched between clock checks
    KNIGHT_STEPS = (11, 15, 25, 27)  # knight moves as bit offsets (+ and -)
    BOARD_BITS = 115          # number of bits in the board representation
    TERRITORY_RINGS = 6       # how many knight moves ahead territory looks

    EXACT, LOWER, UPPER = 0, 1, 2  # transposition table bound types

    def __init__(self, player_id):
        super().__init__(player_id)
        self.nodes = 0        # nodes visited in the current turn
        self.depth = 0        # deepest fully completed iteration this turn
        self.best = None      # best action found so far this turn
        self.table = {}       # transposition table (rebuilt every turn)
        # reach[c] is a bitmask of the cells a knight's move away from cell c.
        # Off-board bits may be set; they vanish when ANDed with the board.
        self.reach = [self.expand(1 << c) for c in range(self.BOARD_BITS)]

    # ------------------------------------------------------------------ #
    #                            Move selection                          #
    # ------------------------------------------------------------------ #
    def get_action(self, state):
        """ Submit successively better moves until time runs out """
        actions = state.actions()
        if not actions:  # game already lost; the caller hangs without a put()
            self.queue.put(None)
            return

        self.best = random.choice(actions)  # never forfeit on time
        self.queue.put(self.best)

        if state.ply_count < 2:
            self.opening_move(state)
        elif not state.terminal_test():
            self.iterative_deepening(state)

    def opening_move(self, state):
        """ Take the center if it is available, otherwise search """
        if state.ply_count == 0:
            self.best = self.CENTER
            self.queue.put(self.best)
        else:
            self.iterative_deepening(state)

    def iterative_deepening(self, state):
        """ Search to depth 1, 2, 3, ... submitting the best move as we go """
        self.nodes = self.depth = 0
        self.table = {}
        own = state.locs[self.player_id] or 0  # None before token is placed
        opp = state.locs[1 - self.player_id]
        moves = [(a, int(a) + own) for a in state.actions()]
        open_cells = self.count(state.board)

        for depth in range(1, open_cells + 1):
            alpha = -2 * self.WIN
            for move in list(moves):
                action, cell = move
                value = -self.negamax(state.board ^ (1 << cell), opp, cell,
                                      depth - 1, 1, -2 * self.WIN, -alpha)
                if value > alpha:
                    alpha = value
                    self.best = action
                    moves.remove(move)     # search this move first next time
                    moves.insert(0, move)
            self.depth = depth
            self.queue.put(self.best)
            if abs(alpha) > self.WIN // 2:
                break  # the outcome is proven; deeper search changes nothing

    def negamax(self, board, me, opp, depth, ply, alpha, beta):
        """ Value of the position for the player to move (located at `me`) """
        self.nodes += 1
        if self.nodes % self.CHECK_INTERVAL == 0:
            self.queue.put(self.best)  # raises StopSearch when time is up

        # Terminal test. "< 2" rather than "== 0" because the isolation library
        # does not count cell 0 (bit value 1) as a liberty in terminal_test().
        # Preferring small ply means fast wins and slow losses.
        targets = board & self.reach[me]
        if targets < 2:
            return ply - self.WIN
        if board & self.reach[opp] < 2:
            return self.WIN - ply
        if depth == 0:
            return self.score(board, me, opp)

        key = (board, me, opp)
        entry = self.table.get(key)
        first = None
        if entry is not None:
            e_depth, e_bound, e_value, first = entry
            if e_depth >= depth:
                if (e_bound == self.EXACT
                        or (e_bound == self.LOWER and e_value >= beta)
                        or (e_bound == self.UPPER and e_value <= alpha)):
                    return e_value

        original_alpha = alpha
        best_value, best_cell = -2 * self.WIN, None
        for cell in self.ordered_cells(board, targets, first, depth):
            value = -self.negamax(board ^ (1 << cell), opp, cell,
                                  depth - 1, ply + 1, -beta, -alpha)
            if value > best_value:
                best_value, best_cell = value, cell
                if value > alpha:
                    alpha = value
                    if alpha >= beta:
                        break

        if best_value >= beta:
            bound = self.LOWER
        elif best_value <= original_alpha:
            bound = self.UPPER
        else:
            bound = self.EXACT
        self.table[key] = (depth, bound, best_value, best_cell)
        return best_value

    def ordered_cells(self, board, targets, first, depth):
        """ List target cells, most promising first, to improve pruning """
        cells = []
        while targets:
            bit = targets & -targets
            cells.append(bit.bit_length() - 1)
            targets ^= bit
        if depth > 1:
            cells.sort(key=lambda c: -self.count(board & self.reach[c]))
        if first is not None:
            cells.remove(first)
            cells.insert(0, first)
        return cells

    # ------------------------------------------------------------------ #
    #                              Heuristic                             #
    # ------------------------------------------------------------------ #
    def score(self, board, me, opp):
        """ Custom heuristic: territory each knight can claim first.

        Both knights spread outwards one knight's move at a time through the
        open cells, the player to move going first. Each cell belongs to
        whoever gets there first. The score is the difference in cells owned.
        """
        mine, theirs = 1 << me, 1 << opp
        total = 0
        for _ in range(self.TERRITORY_RINGS):
            mine = self.expand(mine) & board
            board ^= mine
            theirs = self.expand(theirs) & board
            board ^= theirs
            total += self.count(mine) - self.count(theirs)
        return total

    @staticmethod
    def expand(cells):
        """ Bitmask of every cell one knight's move from any cell in `cells` """
        return (cells << 11 | cells >> 11 | cells << 15 | cells >> 15 |
                cells << 25 | cells >> 25 | cells << 27 | cells >> 27)

    @staticmethod
    def count(cells):
        """ Number of cells in a bitmask """
        return bin(cells).count("1")
