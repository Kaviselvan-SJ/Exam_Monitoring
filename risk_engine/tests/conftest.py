import os
import sys

# Add risk_engine/src and ml/src to sys.path for pytest
src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
ml_src = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ml", "src"))

if src_dir not in sys.path:
    sys.path.insert(0, src_dir)
if ml_src not in sys.path:
    sys.path.insert(0, ml_src)
