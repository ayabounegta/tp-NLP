"""Étape 4 : textométrie, sur le corpus train seulement (dev et test restent cachés)."""
import random
from collections import Counter

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.special import gammaln, logsumexp, xlogy
from wordcloud import WordCloud

from common import CLASSES, MASKS, RESULTS, TEXTO, is_content, load_processed, save_json, tokenize
from kwic import kwic
from plots import BLUE, COLORS, hbar, plt, save

TEXTO.mkdir(parents=True, exist_ok=True)
df = load_processed("train")
df["tokens"] = df["clean"].map(tokenize)
show = lambda w: MASKS.get(w, w)

# ---------- 1. Fréquences ----------
freq = Counter(t for toks in df["tokens"] for t in toks)
content = Counter({w: n for w, n in freq.items() if is_content(w)})
N = sum(freq.values())
stats = {
    "corpus": "train", "comments": len(df), "tokens": N, "forms": len(freq),
    "hapax": sum(n == 1 for n in freq.values()),
    "mean_tokens_per_comment": round(N / len(df), 2),
    "tokens_by_class": {c: int(df.loc[df["sentiment"] == c, "tokens"].map(len).sum()) for c in CLASSES},
    "comments_by_class": {c: int((df["sentiment"] == c).sum()) for c in CLASSES},
}
pd.DataFrame([(show(w), n, round(1e6 * n / N, 1), is_content(w)) for w, n in freq.most_common()],
             columns=["word", "count", "per_million", "content_word"]
             ).to_csv(TEXTO / "frequencies.csv", index=False, encoding="utf-8")

top = content.most_common(25)
fig, ax = plt.subplots(figsize=(7, 7))
hbar(ax, [w for w, _ in top], [n for _, n in top], BLUE,
     "Les 25 mots pleins les plus fréquents (train)", "Nombre d'occurrences")
save(fig, "frequencies.png")

fig, ax = plt.subplots(figsize=(7, 2.6))
hbar(ax, CLASSES, [stats["comments_by_class"][c] for c in CLASSES], [COLORS[c] for c in CLASSES],
     "Nombre de commentaires par classe (train)", "Commentaires")
save(fig, "classes.png")


# ---------- 2. Nuages de mots ----------
def cloud(counts, color):
    return WordCloud(width=900, height=500, background_color="white", max_words=100, random_state=0,
                     color_func=lambda *a, **k: color).generate_from_frequencies(counts)


fig, ax = plt.subplots(figsize=(9, 5))
ax.imshow(cloud(content, BLUE))
ax.axis("off")
save(fig, "wordcloud.png")

fig, axes = plt.subplots(2, 2, figsize=(12, 7.4))
for ax, c in zip(axes.flat, CLASSES):
    counts = Counter(t for toks in df.loc[df["sentiment"] == c, "tokens"] for t in toks if is_content(t))
    ax.imshow(cloud(counts, COLORS[c]))
    ax.set_title(c)
    ax.axis("off")
save(fig, "wordcloud_classes.png")

# ---------- 3. KWIC ----------
rng, rows, kwic_counts = random.Random(0), [], {}
for w in ["love", "hate", "sorry", "wow"]:
    found = kwic(df, w)
    kwic_counts[w] = {"total": len(found), **Counter(r[3] for r in found)}
    rows += rng.sample(found, min(25, len(found)))
pd.DataFrame(rows, columns=["left", "keyword", "right", "sentiment", "id"]
             ).to_csv(TEXTO / "kwic_samples.csv", index=False, encoding="utf-8")
stats["kwic_counts"] = kwic_counts

# ---------- 4. Co-occurrences (deux mots pleins dans le même commentaire) ----------
MIN_WORD, MIN_PAIR = 30, 10
docfreq = Counter(t for toks in df["tokens"] for t in set(toks) if is_content(t))
vocab = sorted(w for w, n in docfreq.items() if n >= MIN_WORD)
idx = {w: i for i, w in enumerate(vocab)}
pairs = [(d, idx[t]) for d, toks in enumerate(df["tokens"]) for t in set(toks) if t in idx]
r, c = map(np.array, zip(*pairs))
X = csr_matrix((np.ones(len(r), dtype=np.int64), (r, c)), shape=(len(df), len(vocab)))
C = (X.T @ X).tocoo()
keep = (C.row < C.col) & (C.data >= MIN_PAIR)
a, b, o11 = C.row[keep], C.col[keep], C.data[keep].astype(float)
f = np.asarray(X.sum(axis=0)).ravel().astype(float)
D = float(len(df))
o12, o21 = f[a] - o11, f[b] - o11
o22 = D - o11 - o12 - o21
e11 = f[a] * f[b] / D
H = lambda *cells: sum(xlogy(x, x) for x in cells)
llr = 2 * (H(o11, o12, o21, o22) - H(f[a], D - f[a]) - H(f[b], D - f[b]) + xlogy(D, D))
cooc = pd.DataFrame({"word1": [vocab[i] for i in a], "word2": [vocab[i] for i in b],
                     "comments": o11.astype(int), "expected": e11.round(2),
                     "pmi": np.log2(o11 / e11).round(2), "llr": llr.round(1)})
cooc = cooc[o11 > e11].sort_values("llr", ascending=False)
cooc.to_csv(TEXTO / "cooccurrences.csv", index=False, encoding="utf-8")
stats["cooccurrence"] = {"vocab": len(vocab), "pairs_kept": len(cooc),
                         "min_word_comments": MIN_WORD, "min_pair_comments": MIN_PAIR}
t = cooc.head(20)
fig, ax = plt.subplots(figsize=(7, 6))
hbar(ax, (t["word1"] + " + " + t["word2"]).tolist(), t["llr"].tolist(), BLUE,
     "Les 20 co-occurrences les plus fortes (train)", "Log-vraisemblance (LLR)")
save(fig, "cooccurrences.png")

# ---------- 5. Spécificités lexicales (Lafon, loi hypergéométrique) ----------
logfact = gammaln(np.arange(N + 2) + 1.0)


def specificity(k, F, T_, Nn):
    """+S : suremploi, -S : sous-emploi, avec S = -log10(probabilité)."""
    over = k >= F * T_ / Nn
    x = np.arange(k, min(F, T_) + 1) if over else np.arange(max(0, F + T_ - Nn), k + 1)
    lp = (logfact[F] - logfact[x] - logfact[F - x] + logfact[Nn - F] - logfact[T_ - x]
          - logfact[Nn - F - T_ + x] - logfact[Nn] + logfact[T_] + logfact[Nn - T_])
    s = max(0.0, -logsumexp(lp) / np.log(10))
    return s if over else -s


single = df[df["sentiment"].isin(CLASSES)]
part = {c: Counter(t for toks in single.loc[single["sentiment"] == c, "tokens"] for t in toks) for c in CLASSES}
size = {c: sum(part[c].values()) for c in CLASSES}
tot = sum(part.values(), Counter())
Ns = sum(size.values())
spec = pd.DataFrame([{"word": show(w), "class": c, "count_in_class": part[c][w], "total": F,
                      "expected": round(F * size[c] / Ns, 1),
                      "specificity": round(specificity(part[c][w], F, size[c], Ns), 2)}
                     for w, F in tot.items() if F >= 10 for c in CLASSES])
spec = spec.sort_values(["class", "specificity"], ascending=[True, False])
spec.to_csv(TEXTO / "specificities.csv", index=False, encoding="utf-8")
stats["specificity"] = {"min_count": 10, "forms": spec["word"].nunique(), "tokens": Ns}

fig, axes = plt.subplots(2, 2, figsize=(12, 9))
for ax, c in zip(axes.flat, CLASSES):
    s = spec[spec["class"] == c].head(15)
    hbar(ax, s["word"].tolist(), s["specificity"].tolist(), COLORS[c], c, "Spécificité (-log10 p)")
fig.suptitle("Mots les plus spécifiques de chaque classe (train)", x=0.02, ha="left", weight="bold")
fig.tight_layout()
save(fig, "specificities.png")

save_json(stats, RESULTS / "textometry.json")

# Contrôle de la formule contre scipy
from scipy.stats import hypergeom
for w in ("thanks", "the", "why"):
    k, F, T_ = part["positive"][w], tot[w], size["positive"]
    ours = specificity(k, F, T_, Ns)
    ref = hypergeom.logsf(k - 1, Ns, F, T_) if ours > 0 else hypergeom.logcdf(k, Ns, F, T_)
    print(f"check {w}: {abs(ours):.4f} vs scipy {-ref / np.log(10):.4f}")
print(stats)
print("top content:", top[:15])
print(cooc.head(12).to_string(index=False))
for c in CLASSES:
    s = spec[spec["class"] == c]
    print(c, "+", list(zip(s["word"], s["specificity"]))[:12], "\n   -", list(zip(s["word"], s["specificity"]))[-5:])
