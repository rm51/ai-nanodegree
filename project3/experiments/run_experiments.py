"""Report experiments, played by run_match.play_matches with fair matches on
(the same code path as `run_match.py -f`), but with a choice of both agents.
usage: python experiments/run_experiments.py CUSTOM OPPONENT ROUNDS PROCESSES TIME_LIMIT
"""
import logging, os, sys
from argparse import Namespace
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from isolation import Agent
from run_match import play_matches, TEST_AGENTS
from experiments.players import Mobility, Territory

AGENTS = dict(TEST_AGENTS, MOBILITY=Agent(Mobility, "Mobility"),
              TERRITORY=Agent(Territory, "Territory"))

if __name__ == "__main__":
    custom, opponent = sys.argv[1:3]
    rounds, procs, limit = map(int, sys.argv[3:6])
    logging.basicConfig(filename="experiments/%s_vs_%s_%d.log" % (custom, opponent, limit),
                        filemode="w", level=logging.INFO)
    args = Namespace(rounds=rounds, processes=procs, time_limit=limit,
                     fair_matches=True, debug=False)
    wins, games = play_matches(AGENTS[custom], AGENTS[opponent], args)
    print("RESULT %s vs %s @%dms: %d/%d = %.1f%%" % (
        custom, opponent, limit, wins, games, 100 * wins / games))
