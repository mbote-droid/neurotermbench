import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

common.main(solver="RK45", rtol=1e-3, atol=1e-6, edges=False)
