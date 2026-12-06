# 提出用コード: Kaiserchronik(フォーラウ写本)の脚韻における <e> の由来

修士論文の第3〜5章の数字を作るコード。`codes/`(作業中に増えたスクリプト)から、本文で使うものだけを整理して作り直した(2026-11-26)。
前の版と同じ入力で同じ数字が出ることを確かめてある(下の「前の版との対応と確認」)。

## 電子付録について

修士論文「„Kaiserchronik“の脚韻における由来の異なるeの区別 ―電子テキストを用いた統計分析―」(東京大学大学院人文社会系研究科、2026年)の電子付録。
入っているのは、コード、手で作った入力(`データ/`)、集計表(`出力/` の一部)。

**入っていないもの**(利用条件を確かめられなかったもの・第三者の辞書の本文):

- 一次資料: 下の「一次資料の入手」の手順で取り、`素材/` に置く。
- `データ/_mwb_cache/`(MWB・BMZ・Lexer の項目のキャッシュ): 初回は `python steps/s03_annotation_sources.py --online` で取り直す(ネットに出る)。
- `出力/` のうち語ごとの表(脚韻の組、`*_pairs.csv`、`*_tokens.csv`、annotation、Köbler・MWB・BMZ の照合の表など。`.gitignore` の一覧): コードを回すと作られる。

### 一次資料の入手

既定では、このフォルダの1つ上に `素材/` を置く(別の場所なら環境変数 `KCHR_SOURCES` にそのフォルダを指定)。

| 置き場所 | 中身 | 入手先 |
|---|---|---|
| `素材/dataverse_files/stav_ms276.tei.xml` | Kaiserchronik digital の A1(Vorau, Stiftsarchiv, StAV-Ms 276)の TEI | heiDATA, https://doi.org/10.11588/data/PEFKJM (2026-09-03 取得) |
| `素材/rem_coraxml/M121Y.xml`・`M121V.xml` | Referenzkorpus Mittelhochdeutsch(ReM)v2.1 の CorA-XML | Zenodo, https://zenodo.org/record/13982324 の `ReM-v2.1_coraxml.zip` |
| `素材/koebler_ahd/ahd_*.html` | Köbler『Althochdeutsches Wörterbuch』6. Aufl. 2014 のオンライン版のページ(26ファイル、windows-1252) | https://www.koeblergerhard.de/ahdwbhin.html |

## 動かし方

```
cd 提出用コード
pip install -r requirements.txt
python run_all.py            # 全部(数十分。並べ替え検定が重い)
python run_all.py --from 4   # 集計だけやり直す(組と annotation はそのまま)
python steps/s06_conditions.py --labels annotation   # 1つの手順だけ
```

出力は `出力/` に作られる(消して作り直してよい)。辞書の照合はキャッシュ(`データ/_mwb_cache/`)だけを使うので、ネットには出ない。

## フォルダ

| 場所 | 中身 |
|---|---|
| `config.py` | パスと共通の設定(並べ替えの回数、Crescentia の範囲)。ほかのファイルはここからパスを取る |
| `kchr/` | 部品(関数)。下の表 |
| `steps/` | 手順(1つずつ実行できるスクリプト)。番号の順に実行する |
| `tools/` | 作業用(提出の数字には使わない)。`fill_page.py`(annotation の page を辞書から埋める、ネットに出る)、`compare_with_old.py`(前の版の出力と比べる) |
| `データ/` | 手で作った入力。下の表 |
| `出力/` | このコードが作るもの |
| `../素材/` | 一次資料(写さない): TEI(Kaiserchronik digital)、ReM の CorA-XML(M121Y・M121V)、Köbler のページ |

### `データ/`(手で作った入力)

| ファイル | 中身 |
|---|---|
| `stav_ms276_couplet_overrides.csv` | 組の手直し。v. 77(写本で相手の行が無い)と v. 519(Schröder S. 32)を「相手の無い行」にする |
| `stav_ms276_e_origin_annotation_manual.csv` | ハルが確認した annotation(2026-11-26 の写し)。使うのは **e_origin・sub_label・source・page・note の列だけ**。ほかの列は手順2・3で作り直す |
| `stav_ms276_secondary_umlaut_candidates.csv` | 二次ウムラウトの候補と、ハルの判定(列 check: 〇 / 要チェック / ×) |
| `_mwb_cache/` | MWB のレンマリストと Wörterbuchnetz(BMZ・Lexer)の項目(JSON、3,241件) |

### `kchr/`(部品)

| ファイル | 中身 | 本文 |
|---|---|---|
| `tei.py` | TEI から本文を読む。段をまたいで物理行をつなぎ、点で詩行に切る。装飾頭文字の位置に印 | 3.2.1 |
| `rem.py` | ReM の CorA-XML を読む。Schröder 番号の詩行、トークンの注釈(lemma・norm・pos)、MWB の ID | 3.2.2 |
| `couplets.py` | 脚韻の組を作る(段落の頭から2行ずつ、写本の綴りをアラインメントで当てる)。確実な段落 | 3.3 |
| `stress.py` | 強勢母音を決め(レンマの最後の片の最初の母音 → 語形で同じ番号の母音、直前の子音で確かめる)、ë / è / review を付ける | 3.4.1 |
| `labels.py` | 脚韻語1語 = 1行の表、ラベルの2つの版(ReM のみ / annotation 込み)、annotation の雛形 | 3.4 |
| `phonology.py` | 後続子音の類、Kadenz、開いた / 閉じた音節、流音の前の型、r の前の型、重い語尾、母音のまとめ方 | 3.1、3.5.3 |
| `pairs.py` | 集計の対象の表(奇数の段落・固有名詞の扱い、重い語尾の除外、相手がラテン語の組の除外) | 3.3.2、3.4.1 |
| `stats.py` | 検定(正確検定、並べ替え検定、群の差、χ² と Holm、検出力) | 3.5 |
| `spelling.py` | 写本の綴りで強勢母音に当たる文字を取る | 3.5.5、4.2 |
| `koebler.py` / `mwb.py` / `bmz.py` | 辞書を引く(Köbler のページ、MWB・BMZ・Lexer のキャッシュ、BMZ・Lexer の頁) | 3.4.2 |

## 流れ

```
素材/TEI ─┐
          ├─ 手順1 組を作る ── 02_脚韻ペア/rhyme_pairs_schroeder.csv(8,678組)── 05_確実な対句/reliable_sections
素材/ReM ─┘                        │
                                   ▼
                     手順2 脚韻語の表・annotation の雛形 ◀── データ/annotation_manual(ハルの列)
                                   │
                                   ▼
          手順3 annotation に根拠の列(Köbler・MWB・BMZ)と to_check・evidence ◀── 素材/koebler_ahd、データ/_mwb_cache
                                   │
                                   ▼
   ラベル: ReM のみ(主の集計)/ annotation 込み(比較用) ── pairs.load_words()
                                   │
     ┌──────────────┬──────────────┼───────────────┬────────────────┐
     ▼              ▼              ▼               ▼                ▼
 手順4 同じ由来   手順5 e 以外   手順6 条件      手順7 頑健性      手順8 綴り
  (4.3)          の母音(4.6)  (4.4・4.5・5)  (4.5 末・4.7)   (4.2・3.2.1)
                                   │
                          手順9 検出力(4.4.2)、手順10 2つの版の比較(4.7)
```

## 手順(`steps/`)

| 手順 | ファイル | すること | 主な出力 | 本文 |
|---|---|---|---|---|
| 1 | `s01_couplets.py` | 脚韻の組と確実な段落 | `02_脚韻ペア/stav_ms276_rhyme_pairs_schroeder.csv`、`05_確実な対句/stav_ms276_reliable_sections_schroeder.csv` | 3.3 |
| 2 | `s02_words_annotation.py` | 脚韻語1語 = 1行の表と、annotation の雛形(ハルの列を引き継ぐ) | `03_e由来分析/stav_ms276_rhyme_words_e_origin.csv`、`…_annotation.csv` | 3.4.1 |
| 3 | `s03_annotation_sources.py` | annotation に辞書の根拠の列、to_check・evidence | `…_annotation.csv` と別表(koebler・mwb_register・bmz_parent・koebler_recheck・koebler_refs) | 3.4.2 |
| 4 | `s04_self_pairing.py` | 同じ由来どうしの組の偏り。1音節韻と2音節韻の差 | `…_self_pairing[_by_syllable|_pairs].csv` | 4.3 |
| 5 | `s05_partner_other.py` | e 以外の母音の相手。ê を除いた版 | `…_partner_other[_test|_pairs|_no_e_long].csv` | 4.6 |
| 6 | `s06_conditions.py` | 後続子音・Kadenz・閉鎖音の前の音節・流音の前の重子音・頑健性・純粋な組と Wesle | `…_by_consonant`・`_kadenz`(流音の前の r・l 別の行を含む)・`_stop_openness`・`_liquid_gemination`・`_stop_open_robustness`・`_purity_wesle`・`_erte_mixed_pairs`(-erte 型の ë–è の組の一覧、詩行番号つき) | 4.4、5.2、5.3、付録 |
| 7 | `s07_robustness.py` | サブラベルの版(Crescentia・借用語・早い e・wizzen・hêrre)、二次ウムラウトの候補を除く | `…_sublabel_robustness`、`…_secondary_umlaut_robustness` | 4.5 末、4.7 |
| 8 | `s08_spelling.py` | 写本の綴り(本文の語、e どうしの組、Bl. 1・8、norm と写本。照合は TEI の abbr) | `06_綴りと由来/…` | 3.2.1、3.4.1、4.2 |
| 9 | `s09_power.py` | 閉鎖音の前の開いた音節の検出力 | `…_stop_open_power[_curve].csv`(ReMのみ) | 4.4.2(脚注)、5.2、5.6 |
| 10 | `s10_compare_labels.py` | ReM のみと annotation 込みの数字を並べる | `ReMのみ/compare_rem_vs_annotation.csv` | 4.7 |
| 11 | `s11_e_long.py` | 長い ê: 後続子音 × 相手(ê / ë / è / 他)と、ê の写本の綴り(abbr)。検定なし | `ReMのみ/…_e_long_partner[_pairs\|_strata]`、`06_綴りと由来/…_e_long_spelling[_tokens]` | 4.2、4.6 |

手順4〜7は `--labels rem`(ReM のみ。出力は `03_e由来分析/ReMのみ/`)と `--labels annotation`(`03_e由来分析/` 直下)の2回。

## annotation の作り方(手順2・3)

annotation は (lemma, norm) ごと1行の確認表(634行)。列は3種類ある。

1. **雛形の列**(手順2): lemma、norm、forms(写本の語形の例)、n_tokens、e_origin_auto(ReM のレンマの自動ラベル)、lemma_vowel、norm_vowel
2. **ハルの列**(`データ/…_manual.csv` から引き継ぐ): e_origin(確定したラベル)、sub_label(借用など)、source・page(根拠の文献と頁)、note
3. **プログラムの根拠の列**(手順3、a〜h の順):
   - a. Köbler の照合(経路1): ReM のレンマの最後の片を、Köbler の項目の `W.: mhd. …` で引き、`E.: germ. *…` の最初の母音を見る → 別表
   - b. `mwb_id`・`mwb_link`: ReM の lemma_idmwb
   - c. `mwb_headword`・`mwb_dicts`・`lexer_etym`・`bmz_etym`: MWB のレジスターと Lexer・BMZ の本文の語源の記述
   - d. `bmz_base`・`bmz_root`: c に語源が無い行で、BMZ の前綴りの無い語・語根の大見出しにさかのぼる
   - e. `koebler_r1`・`koebler_r2`・`koebler_flags`: Köbler の引き直し。経路1(mhd. 形)と経路2(BMZ・Lexer の ahd. 形 → Köbler の見出し)を、
     ReM と Köbler の品詞・性・強弱が合う候補から並べる。取り違えの疑いに印
   - f. `koebler_ref`・`koebler_ref_germ`・`koebler_ref_check`: Köbler の E.: が「s. 〜」だけのとき、参照をたどって語源形を探す(3段まで)
   - g. `source_auto`: a の1位(プログラムが提案する Köbler の項目)
   - h. `to_check`(目で見る理由)と `evidence`(A = Köbler の語源形がラベルと整合 / B = 要確認 / C = BMZ・Lexer の同源語だけ / D = 根拠なし / 対象外)。
     evidence はプログラムの列だけで決める(ハルが source に書いた根拠では上がらない)。

ラベルの整合: ë ↔ germ. *e・*i(Paul 2007 § L 31)、è ↔ germ. *a。

集計でのラベルの使い方:
- **ReM のみ**(本文の主の集計): e_origin_auto の ë / è だけ。review の語と、note に「プログラムの取り違え」とある対象外の行は外す。
  e_origin_auto は、レンマの母音が ë → ë、è・a → è。**レンマが i の過去分詞(VVPP)で語形が e のもの(gesezzen・besezzen・gelegen)も ë**
  (2026-12-04 から。Paul 2007 § M 80–81。前の出力は `../_backup/2026-12-04_過去分詞ë前/`)。
- **annotation 込み**(比較用): e_origin(review の語への提案を含む)。
- どちらも、固有名詞(ReM の品詞 NE)は e のラベルを外し、奇数の段落の組は除く。

## 検定(`kchr/stats.py`)

- 同じ由来どうしの組: ë・è の語の数を固定して、2P 個の席をでたらめに2つずつ組むときの期待値と比べる。本文の p は正確検定(`p_exact`)。
  `p_perm`(並べ替え 20,000 回)も出すが、比較用。
- 偏りの強さは α = (観測 − E) / (1 − E)(`alpha` 列。Krippendorff の α と同じ式)。片方のラベルしかない群では NaN。
- 群の差(流音と閉鎖音など、`stratum_difference()`): α の差の正確検定(両側、2026-11-26 から)。2群を合わせた ëë・ëè・èè の数と
  各群の組の数を固定し、群1 に入る (x, y, z) を全部数える(多変量超幾何)。α が NaN になる配置は Δ = 0、観測の Δα が NaN なら p も NaN(列「注」に理由)。
  比較用に excess の差も出す。前の版(excess の差の並べ替え検定)の出力は `_backup/2026-11-26_α正確検定前/`。
- e 以外の母音の分布: モンテカルロの並べ替え検定(20,000 回)。乱数の種は分析ごとに固定。
  群の差が乱数を使わなくなったので、手順4・6・7の `p_perm`(比較用)は前の版から少し動く。

## 前の版(`codes/`)との対応と確認

| 前の版(`codes/`) | ここ |
|---|---|
| `schroeder_couplets.py`、`reliable_sections_schroeder.py`、`tei_extract.py`・`rem_extract.py`・`reliable_couplets.py`・`rhyme_alignment_check.py` の一部 | `kchr/tei.py`・`rem.py`・`couplets.py`、手順1 |
| `e_origin.py`、`run_e_origin.py` | `kchr/stress.py`・`labels.py`、手順2 |
| `koebler_lookup.py`・`koebler_check_e_origin.py`・`add_mwb_id_to_annotation.py`・`mwb_register_lookup.py`・`bmz_parent_lookup.py`・`koebler_recheck.py`・`add_koebler_recheck_to_annotation.py`・`koebler_follow_refs.py`・`add_koebler_refs_to_annotation.py`・`add_source_auto.py`・`retag_to_check.py` | `kchr/koebler.py`・`mwb.py`、手順3 |
| `e_origin_self_pairing.py` | `kchr/pairs.py`・`stats.py`、手順4 |
| `e_origin_partner_other.py`・`…_no_e_long.py` | 手順5 |
| `e_origin_by_consonant.py`・`e_origin_kadenz.py`・`e_origin_stop_openness.py`・`e_origin_liquid_gemination.py`・`e_origin_stop_open_robustness.py`・`e_origin_purity_wesle.py` | `kchr/phonology.py`、手順6 |
| `sublabel_robustness.py`・`secondary_umlaut_robustness.py` | 手順7 |
| `e_spelling_by_origin.py`・`e_spelling_pairs.py`・`e_spelling_hands.py`・`check_norm_vs_ms_vowel.py` | `kchr/spelling.py`、手順8 |
| `stop_open_power.py` | 手順9(数を手で書かず、手順6の出力から取る) |
| `compare_rem_vs_annotation.py` | 手順10 |
| `fill_page.py`・`bmz_lookup.py` | `tools/fill_page.py`・`kchr/bmz.py` |

入れなかったもの: 旧い組(段ごとに2行ずつ)とその「ずれの疑い」(`aligned` オプション)、置き換え規則などの旧分析、
目視確認の表づくり(`odd_section_candidates.py`・`manuscript_checklist.py`・`make_rhyme_pair_check_table.py`)、
最初の下準備(`prefill_e_annotation.py`。今は手順3の h が to_check を付け直す)、二次ウムラウトの候補の抽出(`secondary_umlaut_candidates.py`。
候補表はハルが記入済みで凍結)、`bmz_check_e_origin.py`(手順3の c・d が代わる)。

**確認**(2026-11-26): 同じ入力で前の版を実行した出力と、ここの出力を `tools/compare_with_old.py` で比べ、値が一致することを確かめた。
変えたのは次の点だけ。
- 「ずれの疑い」の列と、旧い組に関わる行(by_consonant の「ずれの疑いを除く」)を出力から外した。乱数の進み方は前の版と同じにしてあるので、
  ほかの行の p 値は変わらない(`s06_conditions.py` の by_consonant のコメント)。
- 手順10 の self_pairing の比較は、p_perm ではなく本文で使う p_exact を並べる。
