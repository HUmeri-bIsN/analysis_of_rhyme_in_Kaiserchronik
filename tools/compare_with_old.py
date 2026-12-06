"""確認用: 提出用コード/出力/ の CSV を、前のコード(codes/)の出力(プロジェクト直下の 出力先/)と比べる。
同じ名前のファイルを探し、共通の列について、行の数と値(文字列として)が一致するかを表示する。
--sort を付けると、行の順を無視して比べる(列の値で並べ替えてから)。
使い方: python tools/compare_with_old.py [ファイル名の一部 ...] [--sort]
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
NEW = HERE / '出力'
OLD = HERE.parent / '出力先'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    sort = '--sort' in sys.argv
    for new in sorted(NEW.rglob('*.csv')):
        rel = new.relative_to(NEW)
        if args and not any(a in str(rel) for a in args):
            continue
        old = OLD / rel
        if not old.exists():
            print(f'[前の版なし] {rel}')
            continue
        a = pd.read_csv(new, dtype=str, keep_default_na=False)
        b = pd.read_csv(old, dtype=str, keep_default_na=False)
        cols = [c for c in a.columns if c in b.columns]
        only_new = [c for c in a.columns if c not in b.columns]
        only_old = [c for c in b.columns if c not in a.columns]
        a, b = a[cols], b[cols]
        if sort:
            a = a.sort_values(cols).reset_index(drop=True)
            b = b.sort_values(cols).reset_index(drop=True)
        if len(a) != len(b):
            print(f'[行数が違う] {rel}: 新 {len(a)} / 前 {len(b)}  列の違い +{only_new} -{only_old}')
            continue
        diff = (a != b)
        n = int(diff.any(axis=1).sum())
        mark = '一致' if n == 0 else f'{n} 行が違う'
        extra = f'  列の違い +{only_new} -{only_old}' if only_new or only_old else ''
        print(f'[{mark}] {rel}{extra}')
        if n:
            bad = diff.any(axis=0)
            print('    違う列:', {c: int(diff[c].sum()) for c in cols if bad[c]})
            i = diff.any(axis=1).idxmax()
            for c in cols:
                if diff.at[i, c]:
                    print(f'    例(行 {i}) {c}: 新 {a.at[i, c]!r} / 前 {b.at[i, c]!r}')
                    break


if __name__ == '__main__':
    main()
