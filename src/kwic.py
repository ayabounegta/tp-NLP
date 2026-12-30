"""KWIC (mot-clé en contexte). Exemple : python src/kwic.py love --n 10 --sentiment negative"""
import argparse
import random

from common import load_processed, tokenize


def kwic(df, keyword: str, window: int = 6):
    """Renvoie (contexte gauche, mot, contexte droit, classe, id) pour chaque occurrence."""
    keyword = keyword.lower()
    rows = []
    for text, sent, cid in zip(df["clean"], df["sentiment"], df["id"]):
        if keyword not in text:
            continue
        toks = tokenize(text)
        for i, t in enumerate(toks):
            if t == keyword:
                rows.append((" ".join(toks[max(0, i - window):i]), t,
                             " ".join(toks[i + 1:i + 1 + window]), sent, cid))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("keyword")
    p.add_argument("--n", type=int, default=10)
    p.add_argument("--sentiment")
    a = p.parse_args()
    data = load_processed("train")
    if a.sentiment:
        data = data[data["sentiment"] == a.sentiment]
    found = kwic(data, a.keyword)
    print(f"{len(found)} occurrences de « {a.keyword} »")
    for left, k, right, s, _ in random.Random(0).sample(found, min(a.n, len(found))):
        print(f"{left:>45} [{k}] {right:<45} {s}")
