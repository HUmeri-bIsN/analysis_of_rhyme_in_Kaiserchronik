"""全部の手順を順に実行する。出力は 提出用コード/出力/ に作られる(前の出力は上書き)。
使い方: python run_all.py [--from N](N 番目の手順から。例: --from 4 で集計だけやり直す)
並べ替えの回数が多いので、全部で数十分かかる。
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = [
    ('s01_couplets.py', []),
    ('s02_words_annotation.py', []),
    ('s03_annotation_sources.py', []),
    ('s04_self_pairing.py', ['--labels', 'rem']), ('s04_self_pairing.py', ['--labels', 'annotation']),
    ('s05_partner_other.py', ['--labels', 'rem']), ('s05_partner_other.py', ['--labels', 'annotation']),
    ('s06_conditions.py', ['--labels', 'rem']), ('s06_conditions.py', ['--labels', 'annotation']),
    ('s07_robustness.py', ['--labels', 'rem']), ('s07_robustness.py', ['--labels', 'annotation']),
    ('s08_spelling.py', []),
    ('s09_power.py', []),
    ('s10_compare_labels.py', []),
    ('s11_e_long.py', []),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='start', type=int, default=1)
    start = ap.parse_args().start
    for script, args in STEPS:
        if int(script[1:3]) < start:
            continue
        print(f'\n===== {script} {" ".join(args)}', flush=True)
        subprocess.run([sys.executable, '-X', 'utf8', str(HERE / 'steps' / script), *args], check=True)


if __name__ == '__main__':
    main()
