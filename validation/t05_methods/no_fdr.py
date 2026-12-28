"""Bug: a correct test per pair, but no correction for the 276 pairs. About 14 false pairs per dataset."""
import sys
from pathlib import Path

from common import all_pairs, cli

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tasks/t05-spike-synchrony-at-scale/solution"))
import find_synchrony as ref  # noqa: E402


def run(trains, dur):
    return [p for p in all_pairs(len(trains)) if ref.pvalue(trains[p[0]], trains[p[1]]) < 0.05]


cli(run)
