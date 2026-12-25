"""(1) Depth and nodes per move for each heuristic on identical positions at 150 ms.
(2) Head-to-head with both agents limited to the same depth: heuristic accuracy without speed."""
import os, random, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from isolation import Isolation
from experiments.players import Mobility, Territory
from experiments.tune import Clock, Stop
PHASES = [(2, 9), (10, 19), (20, 29), (30, 45)]

def position(seed, phase):
    rng = random.Random(seed)
    while True:
        s = Isolation(); stop = rng.randint(*PHASES[phase])
        while s.ply_count < stop and not s.terminal_test():
            s = s.result(rng.choice(s.actions()))
        if s.ply_count == stop and not s.terminal_test(): return s

def measure(job):
    seed, phase = job
    s = position(seed * 10 + phase, phase); out = []
    for cls in (Mobility, Territory):
        p = cls(s.player()); p.queue = Clock(150)
        try: p.get_action(s); solved = True
        except Stop: solved = False
        out.append((p.depth, p.nodes, solved))
    return phase, out

class NoClock:
    def put(self, x): self.item = x

def fixed(job):
    seed, seat, depth = job
    rng = random.Random(10**6 + seed); s = Isolation()
    for _ in range(2): s = s.result(rng.choice(s.actions()))
    cls = [Mobility, Mobility]; cls[seat] = Territory
    while not s.terminal_test():
        p = cls[s.player()](s.player()); p.queue = NoClock()
        own, opp = s.locs[s.player()], s.locs[1 - s.player()]
        acts = s.actions(); rng.shuffle(acts); p.best = acts[0]
        best = max(acts, key=lambda a: -p.negamax(s.board ^ 1 << (own + a), opp, own + a, depth - 1, 1, -2*p.WIN, 2*p.WIN))
        s = s.result(best)
    return depth, s.utility(seat) > 0

if __name__ == "__main__":
    with Pool(8) as pool:
        rows = pool.map(measure, [(i, ph) for i in range(100) for ph in range(4)])
        for ph in range(4):
            for k, name in enumerate(("Mobility", "Territory")):
                r = [o[k] for p, o in rows if p == ph]; live = [x for x in r if not x[2]]
                d = sorted(x[0] for x in live)
                print("ply %s %-9s solved %3d/100 | unsolved: mean depth %.1f, mean nodes %.0f" % (
                    PHASES[ph], name, len(r) - len(live), sum(d) / max(1, len(d)), sum(x[1] for x in live) / max(1, len(live))))
        for depth, pairs in ((1, 100), (3, 100), (5, 50)):
            res = pool.map(fixed, [(i, seat, depth) for i in range(pairs) for seat in (0, 1)])
            print("fixed depth %d: Territory won %d/%d" % (depth, sum(w for _, w in res), 2 * pairs))
