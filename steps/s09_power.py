"""手順9: 閉鎖音の前の開いた音節で、どの程度の偏りなら検出できたか(4.4.2 の脚注 stop-power、5.2・5.6 で参照)。

手順6 の C(stop_openness、ReM のみ)の「開いた音節」の行(トークン・タイプ)から、組の数・ë の数・ëë の数を取り、
kchr.stats.power() で厳密に計算する: 帰無分布(偶然)で片側5%が有意になる境目と、同じ由来の組1つごとに重み exp(beta) を
掛けた対立仮説での検出力、検出力80%になる beta。
出力(出力/03_e由来分析/ReMのみ/): stav_ms276_e_origin_stop_open_power.csv(単位ごとの要約)、
  stav_ms276_e_origin_stop_open_power_curve.csv(beta ごとの検出力)
使い方: python steps/s09_power.py(手順6 の後)
"""
import sys
from math import exp
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr.stats import power  # noqa: E402


def main():
    out = config.out_dir_e('rem')
    t = pd.read_csv(out / 'stav_ms276_e_origin_stop_openness.csv')
    summary, curve = [], []
    for _, r in t[t['型'] == '開いた音節'].iterrows():
        res = power(int(r['pairs']), int(r['ë_slots']), int(r['obs_ëë']))
        P = res['pairs']
        summary.append({'unit': r['unit'], 'pairs': P, 'ë_slots': res['ë_slots'], 'è_slots': 2 * P - res['ë_slots'],
                        'exp_same': res['exp_same'], 'obs_same': res['obs_same'], 'p_exact': res['p_exact'],
                        'crit_ëë': res['crit_ëë'], 'crit_same': res['crit_same'], 'crit_p': res['crit_p'],
                        'beta80': res['beta80'], 'odds80': exp(res['beta80']), 'same80': res['same80']})
        curve += [{'unit': r['unit'], **c} for c in res['curve']]
        print(f"== {r['unit']}: {P}組, ë {res['ë_slots']}・è {2 * P - res['ë_slots']}")
        print(f"  偶然の期待: 同じ由来 {100 * res['exp_same']:.1f}%")
        print(f"  観測: 同じ由来 {100 * res['obs_same']:.1f}%、p = {res['p_exact']:.3f}")
        print(f"  有意になる境目: ëë >= {res['crit_ëë']} = 同じ由来 >= {100 * res['crit_same']:.1f}%(その p = {res['crit_p']:.3f})")
        print('  beta  オッズ比  同じ由来の期待  検出力')
        for c in res['curve']:
            print(f"  {c['beta']:4.2f}  {c['odds']:5.2f}  {100 * c['exp_same']:5.1f}%  {c['power']:.2f}")
        print(f"  検出力80%: beta = {res['beta80']:.2f}(オッズ比 {exp(res['beta80']):.2f})、"
              f"同じ由来 {100 * res['same80']:.1f}%")
    pd.DataFrame(summary).to_csv(out / 'stav_ms276_e_origin_stop_open_power.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(curve).to_csv(out / 'stav_ms276_e_origin_stop_open_power_curve.csv', index=False, encoding='utf-8-sig')


if __name__ == '__main__':
    main()
