# 提出用コード: Kaiserchronik(フォーラウ写本)の脚韻における <e> の由来

修士論文の第3〜5章の数字を作るコード。本文で使う集計だけを入れてある。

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
pip install -r requirements.txt
python run_all.py            # 全部
python run_all.py --from 4   # 集計だけやり直す(組と annotation はそのまま)
python steps/s06_conditions.py   # 1つの手順だけ
```

出力は `出力/` に作られる(消して作り直してよい)。辞書の照合はキャッシュ(`データ/_mwb_cache/`)だけを使う。
キャッシュが無いときは、先に `python steps/s03_annotation_sources.py --online` を一度実行する(ネットに出る)。

## フォルダ

| 場所 | 中身 |
|---|---|
| `config.py` | パスと共通の設定(並べ替えの回数、Crescentia の範囲)。ほかのファイルはここからパスを取る |
| `kchr/` | 部品(関数)。下の表 |
| `steps/` | 手順(1つずつ実行できるスクリプト)。番号の順に実行する |
| `tools/fill_page.py` | 作業用(本文の数字には使わない)。annotation の page の列を辞書から埋める(ネットに出る) |
| `データ/` | 手で作った入力。下の表 |
| `出力/` | このコードが作るもの |
| `../素材/` | 一次資料(上の「一次資料の入手」) |

### `データ/`(手で作った入力)

| ファイル | 中身 |
|---|---|
| `stav_ms276_couplet_overrides.csv` | 組の手直し。v. 77(写本で相手の行が無い)と v. 519(Schröder S. 32)を「相手の無い行」にする |
| `stav_ms276_e_origin_annotation_manual.csv` | 筆者が確認したラベルの確認表(annotation)。使うのは **e_origin・sub_label・source・page・note の列だけ**。ほかの列は手順2・3で作り直す |
| `stav_ms276_secondary_umlaut_candidates.csv` | 二次ウムラウトの候補と、筆者の判定(列 check: 〇 / 要チェック / ×) |
| `_mwb_cache/` | MWB のレンマリストと Wörterbuchnetz(BMZ・Lexer)の項目(JSON。公開版には含めない) |

### `kchr/`(部品)

| ファイル | 中身 | 本文 |
|---|---|---|
| `tei.py` | TEI から本文を読む。段をまたいで物理行をつなぎ、点で詩行に切る。装飾頭文字の位置に印 | 3.1.1、3.3.1 |
| `rem.py` | ReM の CorA-XML を読む。Schröder 番号の詩行、トークンの注釈(lemma・norm・pos)、MWB の ID | 3.1.2 |
| `couplets.py` | 脚韻の組を作る(段落の頭から2行ずつ、写本の綴りをアラインメントで当てる)。組の作り方に疑いの少ない段落 | 3.3 |
| `stress.py` | 強勢母音を決め(レンマの最後の片の最初の母音 → 語形で同じ番号の母音、直前の子音で確かめる)、ë / è / review を付ける | 3.2.1 |
| `labels.py` | 脚韻語1語 = 1行の表、集計のラベル(ReM のレンマ)、annotation の雛形 | 3.2 |
| `phonology.py` | 後続子音の類、Kadenz、開いた / 閉じた音節、流音の前の型、r の前の型、重い語尾、母音のまとめ方 | 3.4.3 |
| `pairs.py` | 集計の対象の表(奇数の段落・固有名詞の扱い、重い語尾の除外、相手がラテン語の組の除外) | 3.3、3.4 |
| `stats.py` | 検定(正確検定、群の差、χ² の並べ替え検定と Holm、検出力) | 3.4 |
| `spelling.py` | 写本の綴りで強勢母音に当たる文字を取る | 3.4.5、4.2 |
| `koebler.py` / `mwb.py` / `bmz.py` | 辞書を引く(Köbler のページ、MWB・BMZ・Lexer、BMZ・Lexer の頁) | 3.2.2 |

## 流れ

```
素材/TEI ─┐
          ├─ 手順1 組を作る ── 02_脚韻ペア/rhyme_pairs_schroeder.csv ── 05_確実な対句/reliable_sections
素材/ReM ─┘                        │
                                   ▼
                     手順2 脚韻語の表・annotation の雛形 ◀── データ/annotation_manual
                                   │
                                   ▼
          手順3 annotation に根拠の列(Köbler・MWB・BMZ)と to_check・evidence ◀── 素材/koebler_ahd、データ/_mwb_cache
                                   │
                                   ▼
            ラベル: ReM のレンマの自動ラベル ── pairs.load_words()
                                   │
     ┌──────────────┬──────────────┼───────────────┬────────────────┬──────────────┐
     ▼              ▼              ▼               ▼                ▼              ▼
 手順4 同じ由来   手順5 e 以外   手順6 条件      手順7 頑健性      手順8 綴り     手順11 ê
  (4.3)          の母音(4.6)  (4.4・5)       (4.7)            (4.2)          (4.2・4.5)
                                   │
                           手順9 検出力(4.4.2)
```

## 手順(`steps/`)

| 手順 | ファイル | すること | 主な出力 | 本文 |
|---|---|---|---|---|
| 1 | `s01_couplets.py` | 脚韻の組と、組の作り方に疑いの少ない段落 | `02_脚韻ペア/stav_ms276_rhyme_pairs_schroeder.csv`、`05_確実な対句/stav_ms276_reliable_sections_schroeder.csv` | 3.3 |
| 2 | `s02_words_annotation.py` | 脚韻語1語 = 1行の表と、annotation の雛形(手作業の列を引き継ぐ) | `03_e由来分析/stav_ms276_rhyme_words_e_origin.csv`、`…_annotation.csv` | 3.2 |
| 3 | `s03_annotation_sources.py` | annotation に辞書の根拠の列、to_check・evidence | `…_annotation.csv` と別表(koebler・mwb_register・bmz_parent・koebler_recheck・koebler_refs) | 3.2.2 |
| 4 | `s04_self_pairing.py` | 同じ由来同士の組の偏り。1音節韻と2音節韻の差 | `ReMのみ/…_self_pairing[_by_syllable\|_pairs].csv` | 4.3 |
| 5 | `s05_partner_other.py` | e 以外の母音の相手。ê を除いた版 | `ReMのみ/…_partner_other[_test\|_pairs\|_no_e_long].csv` | 4.6 |
| 6 | `s06_conditions.py` | 後続子音・Kadenz・閉鎖音の前の音節・流音の前の重子音・閉鎖音の前の開いた音節の頑健性・純粋な組と Wesle | `ReMのみ/…_by_consonant`・`_kadenz`・`_stop_openness`・`_liquid_gemination`・`_stop_open_robustness`・`_purity_wesle`・`_erte_mixed_pairs` | 4.4、5.2、5.3 |
| 7 | `s07_robustness.py` | 扱いの分かれる語を除いた版(Crescentia・借用語・早い e・hêrre)、二次ウムラウトの候補を除いた版 | `ReMのみ/…_sublabel_robustness`、`…_secondary_umlaut_robustness` | 4.7 |
| 8 | `s08_spelling.py` | 写本の綴り(本文の語、e 同士の組、Bl. 1・8、norm と写本。照合は TEI の abbr) | `06_綴りと由来/…` | 3.1.1、3.4.5、4.2 |
| 9 | `s09_power.py` | 閉鎖音の前の開いた音節の検出力 | `ReMのみ/…_stop_open_power[_curve].csv` | 4.4.2(脚注)、5.2 |
| 11 | `s11_e_long.py` | 長い ê: 後続子音 × 相手(ê / ë / è / 他)と、ê の写本の綴り(abbr)。検定なし | `ReMのみ/…_e_long_partner[_pairs\|_strata]`、`06_綴りと由来/…_e_long_spelling[_tokens]` | 4.2、4.5 |

(手順10 は欠番。)

## annotation の作り方(手順2・3)

annotation は (lemma, norm) ごと1行の確認表(634行)。ReM のラベルの裏付けを確かめるためのもので、集計のラベルは書き換えない(3.2.2)。列は3種類ある。

1. **雛形の列**(手順2): lemma、norm、forms(写本の語形の例)、n_tokens、e_origin_auto(ReM のレンマの自動ラベル)、lemma_vowel、norm_vowel
2. **手作業の列**(`データ/…_manual.csv` から引き継ぐ): e_origin(確かめたラベル)、sub_label(借用など)、source・page(根拠の文献と頁)、note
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
     evidence はプログラムの列だけで決める(手作業で source に書いた根拠では上がらない)。

ラベルの整合: ë ↔ germ. *e・*i(Paul 2007 § L 31)、è ↔ germ. *a。

## 集計のラベル

- ReM のレンマの自動ラベル(e_origin_auto)の ë / è だけを使う。レンマの母音が ë → ë、è・a → è。
  レンマが i の過去分詞(VVPP)で語形が e のもの(gesezzen・besezzen・gelegen)も ë(Paul 2007 § M 80–81)。
- review の語(tuon・mügen・wizzen の語形など)と、annotation の note に「プログラムの取り違え」とある対象外の行(強勢母音の取り違え)は外す。
- 固有名詞(ReM の品詞 NE)は e のラベルを外し、奇数の段落の組は除く。

## 検定(`kchr/stats.py`)

- 同じ由来同士の組: ë・è の語の数を固定して、2P 個の席をでたらめに2つずつ組むときの期待値と比べる。p は正確検定(`p_exact`、片側)。
- 偏りの強さは α = (観測 − E) / (1 − E)(`alpha` 列。Krippendorff の α と同じ式)。片方のラベルしかない群では NaN。
- 群の差(流音と閉鎖音など、`stratum_difference()`): α の差の正確検定(両側)。2群を合わせた ëë・ëè・èè の数と
  各群の組の数を固定し、群1 に入る (x, y, z) を全部数える(多変量超幾何)。α が NaN になる配置は Δ = 0、観測の Δα が NaN なら p も NaN(列「注」に理由)。
- e 以外の母音の分布: χ² 統計量のモンテカルロ並べ替え検定(20,000 回)と、母音ごとの Holm 補正。乱数の種は固定。
  手順7では検定ごとに同じ種から始める。綴りの ⟨æ⟩ の割合の差(手順8)もレンマ単位の並べ替え検定。乱数を使うのはこの2つだけ。
- 検出力(手順9): 同じ由来の組1つごとに重み exp(β) を掛けた分布で、正確検定(片側5%)が有意になる確率。
