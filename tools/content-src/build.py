import sys
from framework import build
import m01_04
try:
    import m05_08
except ImportError: pass
try:
    import m09_11
except ImportError: pass
try:
    import m12_13
except ImportError: pass
try:
    import m14_15
except ImportError: pass
try:
    import m16_17
except ImportError: pass
from framework import MODULES
import lessons_extra
lessons_extra.apply(MODULES)
build(set(sys.argv[1:]) or None)
