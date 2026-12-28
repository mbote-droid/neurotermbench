import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

common.main(solver="Radau", rtol=1e-9, atol=1e-11)
