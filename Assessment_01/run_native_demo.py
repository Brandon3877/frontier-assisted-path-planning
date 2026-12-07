"""Run an unmodified upstream main() and save its final figure without a GUI."""
import json
import runpy
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

source, destination = map(Path, sys.argv[1:3])
sys.path.insert(0, str(source.parent))
plt.pause = lambda *args, **kwargs: None
def save_figures(*args, **kwargs):
    for number in plt.get_fignums():
        plt.figure(number).savefig(destination, dpi=150, bbox_inches='tight')
plt.show = save_figures
runpy.run_path(str(source), run_name='__main__')
print(json.dumps({'source': str(source), 'figure': str(destination), 'status': 'completed'}))
