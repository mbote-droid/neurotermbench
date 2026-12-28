"""Bug: reports every pair."""
from common import all_pairs, cli

cli(lambda trains, dur: all_pairs(len(trains)))
