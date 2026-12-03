import sys
from framework import build
import m01_04
try:
    import m05_08
except ImportError: pass
try:
    import m09_11
except ImportError: pass
build(set(sys.argv[1:]) or None)
