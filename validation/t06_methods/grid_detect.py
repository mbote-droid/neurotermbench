import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

common.main(detect="grid", grid=0.1)
