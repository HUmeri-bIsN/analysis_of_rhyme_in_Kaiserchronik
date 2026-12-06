"""パスと共通の設定。ほかのファイルはすべてここからパスを取る。

フォルダ:
  素材/(プロジェクト直下)  … 一次資料。TEI(Kaiserchronik digital)、ReM の CorA-XML、Köbler のページ。このフォルダには写さない
  提出用コード/データ/      … 手で作った入力(組の手直し、annotation の手作業の列、二次ウムラウトの候補の判定、辞書のキャッシュ)
  提出用コード/出力/        … このコードが作るもの(消して作り直してよい)
"""
import os
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
PROJECT = CODE_DIR.parent

# ---- 一次資料(読むだけ) ----
# 既定はこのフォルダの1つ上の 素材/。別の場所に置くときは環境変数 KCHR_SOURCES でフォルダを指定する。
SOURCES = Path(os.environ['KCHR_SOURCES']) if os.environ.get('KCHR_SOURCES') else PROJECT / '素材'
TEI = SOURCES / 'dataverse_files' / 'stav_ms276.tei.xml'          # Kaiserchronik digital, A1(フォーラウ写本)
REM_Y = SOURCES / 'rem_coraxml' / 'M121Y.xml'                       # ReM: フォーラウ写本(3区間を除く)
REM_V = SOURCES / 'rem_coraxml' / 'M121V.xml'                       # ReM: 残りの3区間(MiGraKo)
REM_FILES = [REM_Y, REM_V]
KOEBLER_DIR = SOURCES / 'koebler_ahd'                               # Köbler『Althochdeutsches Wörterbuch』のページ(ahd_*.html)

# ---- 手で作った入力 ----
DATA = CODE_DIR / 'データ'
OVERRIDES = DATA / 'stav_ms276_couplet_overrides.csv'               # 組の手直し(相手の無い行など)
ANNOTATION_MANUAL = DATA / 'stav_ms276_e_origin_annotation_manual.csv'  # annotation(ハルの記入の列はここから取る)
SECONDARY_UMLAUT = DATA / 'stav_ms276_secondary_umlaut_candidates.csv'  # 二次ウムラウトの候補(列 check がハルの判定)
MWB_CACHE = DATA / '_mwb_cache'                                     # MWB・Wörterbuchnetz から取った項目(JSON)

# ---- 出力 ----
OUT = CODE_DIR / '出力'
OUT_PAIRS = OUT / '02_脚韻ペア'
OUT_E = OUT / '03_e由来分析'
OUT_RELIABLE = OUT / '05_確実な対句'
OUT_SPELLING = OUT / '06_綴りと由来'

PAIRS = OUT_PAIRS / 'stav_ms276_rhyme_pairs_schroeder.csv'
WORDS = OUT_E / 'stav_ms276_rhyme_words_e_origin.csv'
ANNOTATION = OUT_E / 'stav_ms276_e_origin_annotation.csv'
RELIABLE_SECTIONS = OUT_RELIABLE / 'stav_ms276_reliable_sections_schroeder.csv'

# ---- 集計の設定 ----
N_PERM = 20000        # モンテカルロ並べ替えの回数
CRESCENTIA = (11352, 12812)   # Schröder 版の詩行番号(Kaiserchronik digital の章 30.1–30.3)


def out_dir_e(labels):
    """e の集計の出力先。labels = 'rem'(ReM のレンマだけ。本文の主の集計)/ 'annotation'(手作業の確認込み。比較用)。"""
    d = OUT_E / 'ReMのみ' if labels == 'rem' else OUT_E
    d.mkdir(parents=True, exist_ok=True)
    return d
