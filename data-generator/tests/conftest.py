import os
import sys

# Ensure data-generator/src and data-pipeline/src are on sys.path for test discovery
src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
pipeline_src = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data-pipeline", "src"))

if src_dir not in sys.path:
    sys.path.insert(0, src_dir)
if pipeline_src not in sys.path:
    sys.path.insert(0, pipeline_src)
