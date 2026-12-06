"""検定。

1. 同じ由来どうしの組の偏り(stats()):
   帰無仮説 = ë / è のラベルが組とは無関係に並んでいる。P 組(2P 個の席)に ë が n_ë 個あり、でたらめに2つずつ組むときと比べる。
     期待値 E[ëë] = P · n_ë(n_ë−1) / (N(N−1))、N = 2P(è も同じ。ëè は残り)
     p_exact … 正確な片側 p 値(本文で使う値。2026-11-24 決定)。ë–ë が k 組・ë–è が m 組・è–è が j 組になる置き方は
               P!/(k! m! j!) · 2^m、全体は C(2P, n_ë)。Hardy–Weinberg 平衡の正確検定と同じ構造(Wigginton/Cutler/Abecasis 2005)。
     p_perm  … 同じことを並べ替え(N_PERM 回)で求めた値。比較のために残す(本文では使わない)。
               2026-11-26 に群の差の検定を正確計算に変えて乱数を使わなくなったので、p_perm の値は前の版から少し動く。
     alpha   … 偏りの強さ α = (観測 − E) / (1 − E) = 1 − 観測の ë–è / 期待の ë–è(E = 同じ由来どうしの期待の割合)。
               Krippendorff の α(名義尺度・評定者2人・欠損なし)と同じ式。片方のラベルしかないときは NaN。
2. 二つの群で偏りの強さが違うか(stratum_difference()): α の差の正確検定(両側、2026-11-26 ハル決定)。
   2つの群を合わせた組の型の数 (ëë, ëè, èè) と、各群の組の数を固定し、群1 に入る (x, y, z) を全部数える(多変量超幾何)。
   |Δα| が観測以上になる配置の確率の合計が p。どちらかの群の α が NaN になる配置は Δ = 0、観測の Δα が NaN なら p も NaN。
   先例: Donner/Zou 2002(一致係数の群の比較)、Goudet/Perrin/Waser 2002(F_IS の差を群のラベルの振り直しで検定)。
3. e 以外の母音の相手の分布が ë と è で違うか(partner_test()): χ² 統計量の並べ替え検定。母音ごとの並べ替え検定と Holm 補正。
4. 検出力(power()): 同じ由来の組1つごとに重み exp(beta) を掛けた分布で、片側5%の並べ替え検定が有意になる確率。
"""
from math import exp, lgamma, log

import numpy as np

import config

N_PERM = config.N_PERM


def exact_p_same(P, n_e, obs_ee):
    N = 2 * P
    if P == 0:
        return np.nan
    log_total = lgamma(N + 1) - lgamma(n_e + 1) - lgamma(N - n_e + 1)
    p = 0.0
    for k in range(obs_ee, n_e // 2 + 1):
        m = n_e - 2 * k
        j = P - k - m
        if m < 0 or j < 0:
            continue
        p += exp(lgamma(P + 1) - lgamma(k + 1) - lgamma(m + 1) - lgamma(j + 1) + m * log(2) - log_total)
    return min(p, 1.0)


def stats(labels1, labels2, rng):
    a = np.asarray(labels1) == 'ë'
    b = np.asarray(labels2) == 'ë'
    P = len(a)
    N = 2 * P
    n_e = int(a.sum() + b.sum())
    n_u = N - n_e
    obs_ee = int((a & b).sum())
    obs_uu = int((~a & ~b).sum())
    obs_eu = P - obs_ee - obs_uu
    exp_ee = P * n_e * (n_e - 1) / (N * (N - 1)) if N > 1 else np.nan
    exp_uu = P * n_u * (n_u - 1) / (N * (N - 1)) if N > 1 else np.nan
    exp_eu = P - exp_ee - exp_uu
    slots = np.concatenate([a, b])
    perm_ee = np.empty(N_PERM, dtype=int)
    for i in range(N_PERM):
        s = rng.permutation(slots)
        perm_ee[i] = (s[:P] & s[P:]).sum()
    p_value = (np.sum(perm_ee >= obs_ee) + 1) / (N_PERM + 1)
    return {
        'pairs': P, 'ë_slots': n_e, 'è_slots': n_u,
        'obs_ëë': obs_ee, 'exp_ëë': round(exp_ee, 1), 'obs/exp_ëë': round(obs_ee / exp_ee, 2) if exp_ee else np.nan,
        'obs_ëè': obs_eu, 'exp_ëè': round(exp_eu, 1), 'obs/exp_ëè': round(obs_eu / exp_eu, 2) if exp_eu else np.nan,
        'obs_èè': obs_uu, 'exp_èè': round(exp_uu, 1), 'obs/exp_èè': round(obs_uu / exp_uu, 2) if exp_uu else np.nan,
        'same_share_obs': round((obs_ee + obs_uu) / P, 3),
        'same_share_exp': round((exp_ee + exp_uu) / P, 3),
        'alpha': round(alpha_counts(obs_ee, obs_eu, obs_uu), 3),
        'p_perm': round(p_value, 4),
        'p_exact': float(f'{exact_p_same(P, n_e, obs_ee):.4g}'),
    }


def stats_rows(g, rng, **keys):
    """トークンとタイプ(レンマの組の異なり)の2行。組が2つ未満の単位は飛ばす。"""
    rows = []
    for unit, h in (('トークン', g), ('タイプ', g.drop_duplicates('type_key'))):
        if len(h) < 2:
            continue
        rows.append({**keys, 'unit': unit, **stats(h['e_origin'], h['partner_e_origin'], rng)})
    return rows


def pair_counts(g):
    """組の型の数 (ëë, ëè, èè)。"""
    a = g['e_origin'].to_numpy() == 'ë'
    b = g['partner_e_origin'].to_numpy() == 'ë'
    ee, uu = int((a & b).sum()), int((~a & ~b).sum())
    return ee, len(a) - ee - uu, uu


def _exp_same(ee, eu, uu):
    """偶然の期待値 E(同じ由来どうしの割合)。2P 個の席から戻さずに2つ引いて同じラベルになる確率。"""
    P = ee + eu + uu
    N = 2 * P
    if N < 2:
        return np.nan
    n_e = 2 * ee + eu
    n_u = N - n_e
    return (n_e * (n_e - 1) + n_u * (n_u - 1)) / (N * (N - 1))


def excess_counts(ee, eu, uu):
    P = ee + eu + uu
    return (ee + uu) / P - _exp_same(ee, eu, uu) if P else np.nan


def alpha_counts(ee, eu, uu):
    """α = excess / (1 − E) = 1 − 観測の ë–è の割合 / 期待の ë–è の割合。
    Krippendorff の α(名義尺度・評定者2人・欠損なし)と同じ式。1 − E = 0(片方のラベルしかない)なら NaN。"""
    P = ee + eu + uu
    E = _exp_same(ee, eu, uu)
    if not P or np.isnan(E) or 1 - E <= 1e-12:
        return np.nan
    return 1 - (eu / P) / (1 - E)


def excess(g):
    """同じ由来どうしの割合 − 偶然の期待値。"""
    return excess_counts(*pair_counts(g))


def alpha(g):
    return alpha_counts(*pair_counts(g))


def _log_comb(n, k):
    return lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1)


def exact_difference(c1, c2):
    """二つの群の α の差の正確検定(両側)。c1, c2 = (ëë, ëè, èè)。
    組の型(どの組が ëë・ëè・èè か)と各群の組の数を固定し、どの組がどちらの群に入るかだけを偶然とみなす。
    群1 に (x, y, z) が入る確率は C(T_ëë,x)·C(T_ëè,y)·C(T_èè,z) / C(P,P1)(多変量超幾何)。
    統計量 Δ = α1 − α2。どちらかの α が NaN になる配置は Δ = 0 とする。
    戻り値: (Δ_obs, p)。観測の Δ が NaN なら (NaN, NaN)。"""
    T = [a + b for a, b in zip(c1, c2)]
    P, P1 = sum(T), sum(c1)
    d_obs = alpha_counts(*c1) - alpha_counts(*c2)
    if np.isnan(d_obs):
        return np.nan, np.nan
    log_total = _log_comb(P, P1)
    p = 0.0
    for x in range(max(0, P1 - T[1] - T[2]), min(T[0], P1) + 1):
        for y in range(max(0, P1 - x - T[2]), min(T[1], P1 - x) + 1):
            z = P1 - x - y
            d = alpha_counts(x, y, z) - alpha_counts(T[0] - x, T[1] - y, T[2] - z)
            if np.isnan(d):
                d = 0.0
            if abs(d) >= abs(d_obs) - 1e-12:
                p += exp(_log_comb(T[0], x) + _log_comb(T[1], y) + _log_comb(T[2], z) - log_total)
    return d_obs, min(p, 1.0)


def stratum_difference(p, s1, s2, rng=None, col='stratum'):
    """群 s1 と s2 で偏りの強さ(α)が違うかの正確検定(両側、exact_difference())。群は列 col で決める。
    rng は前の版(並べ替え検定)との互換のために受けるだけで、使わない。excess の差も比較用に残す。"""
    g = p[p[col].isin([s1, s2])]
    c1, c2 = pair_counts(g[g[col] == s1]), pair_counts(g[g[col] == s2])
    a1, a2 = alpha_counts(*c1), alpha_counts(*c2)
    d, pv = exact_difference(c1, c2)
    note = ''
    if np.isnan(d):
        one = [s for s, a in ((s1, a1), (s2, a2)) if np.isnan(a)]
        note = '、'.join(one) + ' はラベルが片方だけ(α が定義できない)ので検定しない'
    return {'比較': f'{s1} − {s2}',
            f'alpha_{s1}': round(a1, 3), f'alpha_{s2}': round(a2, 3), '差(α)': round(d, 3),
            'p_exact(両側)': float(f'{pv:.4g}') if not np.isnan(pv) else np.nan,
            f'excess_{s1}': round(excess_counts(*c1), 3), f'excess_{s2}': round(excess_counts(*c2), 3),
            '差(excess)': round(excess_counts(*c1) - excess_counts(*c2), 3), '注': note}


def chi2(tab):
    expd = tab.sum(1, keepdims=True) * tab.sum(0, keepdims=True) / tab.sum()
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.nansum((tab - expd) ** 2 / expd)


def holm(p):
    k = len(p)
    out = np.empty(k)
    running = 0.0
    for rank, j in enumerate(np.argsort(p)):
        running = max(running, min(1.0, (k - rank) * p[j]))
        out[j] = running
    return out


def partner_test(g, rng):
    """e 以外の母音の相手の分布(列 partner_vowel)が ë と è で違うか。戻り値: (母音ごとの行, 全体の検定)。"""
    cats = sorted(g['partner_vowel'].unique())
    is_e = (g['e_origin'] == 'ë').to_numpy()
    cat_idx = g['partner_vowel'].map({c: i for i, c in enumerate(cats)}).to_numpy()
    k = len(cats)

    def table(lab):
        t = np.zeros((2, k))
        np.add.at(t, (np.where(lab, 0, 1), cat_idx), 1)
        return t

    obs = table(is_e)
    perm_chi, perm_e = np.empty(N_PERM), np.empty((N_PERM, k))
    for i in range(N_PERM):
        t = table(rng.permutation(is_e))
        perm_chi[i] = chi2(t)
        perm_e[i] = t[0]
    n_e, n = obs[0].sum(), obs.sum()
    col = obs.sum(0)
    exp_e = col * n_e / n
    p_cat = ((np.abs(perm_e - exp_e) >= np.abs(obs[0] - exp_e) - 1e-9).sum(0) + 1) / (N_PERM + 1)
    p_holm = holm(p_cat)
    rows = []
    for j, c in enumerate(cats):
        sub = g[g['partner_vowel'] == c]
        rows.append({
            'partner_vowel': c, 'n': int(col[j]),
            'ë_obs': int(obs[0, j]), 'ë_exp': round(exp_e[j], 1),
            'è_obs': int(obs[1, j]), 'è_exp': round(col[j] - exp_e[j], 1),
            'ë_share_of_row': round(obs[0, j] / n_e, 3), 'è_share_of_row': round(obs[1, j] / (n - n_e), 3),
            'ë_obs/exp': round(obs[0, j] / exp_e[j], 2), 'è_obs/exp': round(obs[1, j] / (col[j] - exp_e[j]), 2),
            'p_perm': round(p_cat[j], 4), 'p_holm': round(p_holm[j], 4),
            'ë_examples': ' / '.join(sub[sub['e_origin'] == 'ë']['type_key'].value_counts().head(4).index),
            'è_examples': ' / '.join(sub[sub['e_origin'] == 'è']['type_key'].value_counts().head(4).index),
        })
    test = {'n': int(n), 'ë': int(n_e), 'è': int(n - n_e), 'categories': k, 'chi2': round(chi2(obs), 2),
            'p_perm': round((np.sum(perm_chi >= chi2(obs) - 1e-9) + 1) / (N_PERM + 1), 4)}
    return rows, test


# ---------- 検出力 ----------
def weighted_dist(P, n_e, beta=0.0):
    """{ëë の数 k: (ëè の数, èè の数, 確率)}。beta = 0 が偶然(帰無分布)。"""
    out = {}
    for k in range(0, n_e // 2 + 1):
        m = n_e - 2 * k
        j = P - k - m
        if m < 0 or j < 0:
            continue
        out[k] = (m, j, lgamma(P + 1) - lgamma(k + 1) - lgamma(m + 1) - lgamma(j + 1) + m * log(2) + beta * (k + j))
    mx = max(v[2] for v in out.values())
    z = sum(exp(v[2] - mx) for v in out.values())
    return {k: (m, j, exp(lw - mx) / z) for k, (m, j, lw) in out.items()}


def power(P, n_e, obs_k, betas=(0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5)):
    """有意になる境目と、beta ごとの検出力、検出力80%になる beta。"""
    d0 = weighted_dist(P, n_e)
    ks = sorted(d0)
    tail = {k: sum(d0[x][2] for x in ks if x >= k) for k in ks}
    crit = min(k for k in ks if tail[k] <= 0.05)
    res = {'pairs': P, 'ë_slots': n_e, 'obs_ëë': obs_k,
           'exp_same': sum((P - d0[k][0]) * d0[k][2] for k in ks) / P,
           'obs_same': (P - d0[obs_k][0]) / P, 'p_exact': tail[obs_k],
           'crit_ëë': crit, 'crit_same': (P - d0[crit][0]) / P, 'crit_p': tail[crit], 'curve': []}
    for beta in betas:
        d = weighted_dist(P, n_e, beta)
        es = sum((P - d[k][0]) * d[k][2] for k in d)
        res['curve'].append({'beta': beta, 'odds': exp(beta), 'exp_same': es / P,
                             'power': sum(d[k][2] for k in d if k >= crit)})
    lo, hi = 0.0, 5.0
    for _ in range(60):
        mid = (lo + hi) / 2
        d = weighted_dist(P, n_e, mid)
        if sum(d[k][2] for k in d if k >= crit) < 0.8:
            lo = mid
        else:
            hi = mid
    d = weighted_dist(P, n_e, hi)
    res['beta80'] = hi
    res['same80'] = sum((P - d[k][0]) * d[k][2] for k in d) / P
    return res
