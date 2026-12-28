import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

common.main(fixed_dt=0.01, order=1)
