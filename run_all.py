import os
import subprocess
import sys

ROOT = os.path.dirname(__file__)


def run_cmd(cmd: list[str]):
    print("Running:", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=ROOT)
    if proc.returncode != 0:
        sys.exit(proc.returncode)


def pick_input(folder: str) -> str:
    p1 = os.path.join(ROOT, folder, 'input.json')
    p2 = os.path.join(ROOT, folder, 'example_input.json')
    return p1 if os.path.exists(p1) else p2


if __name__ == "__main__":
    py = sys.executable or 'python'
    # Q1
    run_cmd([py, os.path.join('Q1', 'main.py'), '--input', pick_input('Q1'), '--out', os.path.join('Q1', 'outputs'), '--fig', os.path.join('Q1', 'figures')])
    # Q2
    run_cmd([py, os.path.join('Q2', 'main.py'), '--input', pick_input('Q2'), '--out', os.path.join('Q2', 'outputs'), '--fig', os.path.join('Q2', 'figures')])
    # Q3
    run_cmd([py, os.path.join('Q3', 'main.py'), '--input', pick_input('Q3'), '--out', os.path.join('Q3', 'outputs'), '--fig', os.path.join('Q3', 'figures')])
    # Q4
    run_cmd([py, os.path.join('Q4', 'main.py'), '--input', pick_input('Q4'), '--out', os.path.join('Q4', 'outputs'), '--fig', os.path.join('Q4', 'figures')])
    print('All tasks completed.')
