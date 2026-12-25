"""Fast in-process comparison of heuristic variants against the baseline.
Used only for choosing the heuristic; reported results come from run_experiments.py.
Every random opening is played twice with the seats swapped."""
import os, random, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from isolation import Isolation
from experiments.players import Mobility, Territory

class Stop(Exception): pass
class Clock:
    def __init__(self, ms): self.end = time.perf_counter() + ms / 1000
    def put(self, x):
        if time.perf_counter() > self.end: raise Stop
        self.item = x

class R1(Territory): TERRITORY_RINGS = 1
class R2(Territory): TERRITORY_RINGS = 2
class R3(Territory): TERRITORY_RINGS = 3
class R4(Territory): TERRITORY_RINGS = 4
class R6(Territory): TERRITORY_RINGS = 6
class R12(Territory): TERRITORY_RINGS = 12
class R3Mob(Territory):
    def score(self, b, me, opp):
        return (super().score(b, me, opp) + self.count(b & self.reach[me])
                - self.count(b & self.reach[opp]))
VARIANTS = dict(R1=R1, R2=R2, R3=R3, R4=R4, R6=R6, R12=R12, R3Mob=R3Mob)

def choose(cls, state, ms):
    p = cls(state.player()); p.queue = Clock(ms)
    try: p.get_action(state)
    except Stop: pass
    return p.queue.item

def game(job):
    name, seed, seat, ms = job
    rng = random.Random(seed)
    s = Isolation()
    for _ in range(2): s = s.result(rng.choice(s.actions()))
    players = [Mobility, Mobility]; players[seat] = VARIANTS[name]
    while not s.terminal_test(): s = s.result(choose(players[s.player()], s, ms))
    return name, s.utility(seat) > 0

if __name__ == "__main__":
    ms, pairs = int(sys.argv[1]), int(sys.argv[2])
    jobs = [(v, i, seat, ms) for i in range(pairs) for v in VARIANTS for seat in (0, 1)]
    wins = dict.fromkeys(VARIANTS, 0)
    with Pool(8) as pool:
        for name, won in pool.imap_unordered(game, jobs): wins[name] += won
    for v, w in wins.items(): print("%-6s %3d/%d  %.1f%%" % (v, w, 2 * pairs, 50 * w / pairs))
