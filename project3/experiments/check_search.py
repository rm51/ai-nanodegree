"""Correctness: compare the bitboard negamax with a plain minimax written against the library's own API."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from isolation import Isolation
from my_custom_player import CustomPlayer

class Q:
    def put(self, x): pass

def ref(state, depth, ply, p):
    """negamax using only Isolation methods"""
    me = state.player()
    if state.terminal_test():
        return (p.WIN - ply) if state.utility(me) > 0 else (ply - p.WIN)
    if depth == 0:
        return p.score(state.board, state.locs[me], state.locs[1 - me])
    return max(-ref(state.result(a), depth - 1, ply + 1, p) for a in state.actions())

random.seed(1)
n = terminal = zero = 0
while n < 1500:
    s = Isolation()
    stop = random.randint(2, 70)
    while s.ply_count < stop and not s.terminal_test():
        s = s.result(random.choice(s.actions()))
    if s.ply_count < 2: continue
    me = s.player()
    p = CustomPlayer(me); p.queue = Q()
    d = random.randint(0, 3)
    terminal += s.terminal_test()
    zero += any(0 in s.liberties(l) for l in s.locs)
    got = p.negamax(s.board, s.locs[me], s.locs[1 - me], d, 0, -2*p.WIN, 2*p.WIN)
    assert got == ref(s, d, 0, p), (s, d, got)
    n += 1
print("ok:", n, "positions,", terminal, "terminal,", zero, "with cell 0 as a liberty")
