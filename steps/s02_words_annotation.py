"""手順2: 脚韻語1語 = 1行の表と、手作業の確認表(annotation)の雛形を作る(3.4)。

1. 脚韻の組の表から、脚韻語の表を作る。各語に強勢母音と自動ラベル(e_origin_auto = ë / è / review)を付ける。
2. annotation = (lemma, norm) ごとの確認表。語形の強勢母音が e の語だけ。
   ハルが記入した列(e_origin・sub_label・source・page・note)は データ/stav_ms276_e_origin_annotation_manual.csv から引き継ぐ。
   根拠の列(辞書の照合)は手順3で足す。
入力: 出力/02_脚韻ペア/stav_ms276_rhyme_pairs_schroeder.csv、データ/stav_ms276_e_origin_annotation_manual.csv
出力: 出力/03_e由来分析/stav_ms276_rhyme_words_e_origin.csv、stav_ms276_e_origin_annotation.csv
使い方: python steps/s02_words_annotation.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr import labels  # noqa: E402


def main():
    config.OUT_E.mkdir(parents=True, exist_ok=True)
    words = labels.build_rhyme_word_table(pd.read_csv(config.PAIRS))
    words.to_csv(config.WORDS, index=False, encoding='utf-8-sig')
    print('脚韻語', len(words), words['e_origin_auto'].value_counts().to_dict())

    manual = pd.read_csv(config.ANNOTATION_MANUAL, dtype=str, keep_default_na=False)
    ann = labels.merge_manual(labels.annotation_template(words), manual)
    ann.to_csv(config.ANNOTATION, index=False, encoding='utf-8-sig')
    new = ann.merge(manual[['lemma', 'norm']], on=['lemma', 'norm'], how='left', indicator=True)
    gone = manual.merge(ann[['lemma', 'norm']], on=['lemma', 'norm'], how='left', indicator=True)
    print(f'annotation {len(ann)} 行(手作業の表に無い新しい行 {(new["_merge"] == "left_only").sum()}、'
          f'手作業の表にあって消えた行 {(gone["_merge"] == "left_only").sum()})')
    print(ann['e_origin'].value_counts(dropna=False).to_dict())


if __name__ == '__main__':
    main()
