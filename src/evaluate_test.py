"""Étape 5b : évaluation finale sur test, UNE SEULE FOIS, avec le modèle choisi sur dev."""
import sys

import joblib
import numpy as np

import rules
from common import CLASSES, MODELS, RESULTS, load_processed, save_json
from plots import INK, MUTED, plt, save
from train import scores
from matplotlib.colors import LinearSegmentedColormap

OUT = RESULTS / "test_metrics.json"
if OUT.exists():
    sys.exit(f"{OUT.name} existe déjà : le test ne doit servir qu'une fois.")

best = joblib.load(MODELS / "best_model.joblib")
predict = best["model"].predict if best["model"] is not None else rules.predict
df = load_processed("test")
te = df[df["usable"] == "True"]
y, pred = te["sentiment"].to_numpy(), np.asarray(predict(te["clean"]))
res = {"model": best["name"], "test_size": len(te), "classes": CLASSES, **scores(y, pred)}

# Intervalle de confiance à 95 % : 2000 rééchantillonnages des commentaires de test
code = {c: i for i, c in enumerate(CLASSES)}
cells = np.array([code[a] * 4 + code[b] for a, b in zip(y, pred)])
rng, f1s = np.random.default_rng(0), []
for _ in range(2000):
    cm = np.bincount(rng.choice(cells, len(cells)), minlength=16).reshape(4, 4)
    f1s.append((2 * np.diag(cm) / (cm.sum(0) + cm.sum(1))).mean())
res["macro_f1_ci95"] = [round(float(v), 4) for v in np.percentile(f1s, [2.5, 97.5])]

# Les commentaires « mixed » n'ont pas une bonne réponse unique : on vérifie seulement
# si la prédiction fait partie de leurs groupes annotés.
mx = df[df["sentiment"] == "mixed"]
ok = [p in g.split(",") for p, g in zip(predict(mx["clean"]), mx["groups"])]
res["mixed"] = {"size": len(mx), "prediction_in_annotated_groups": round(float(np.mean(ok)), 4)}
save_json(res, OUT)
te.assign(predicted=pred)[["id", "text", "emotions", "sentiment", "predicted"]].to_csv(
    RESULTS / "test_predictions.csv", index=False, encoding="utf-8")

cm = np.array(res["confusion_matrix"])
pct = cm / cm.sum(1, keepdims=True)
fig, ax = plt.subplots(figsize=(6.4, 5.4))
ax.imshow(pct, cmap=LinearSegmentedColormap.from_list("b", ["#f4f9ff", "#84b9f3", "#257de0", "#0e3d7e"]), vmin=0, vmax=1)
for i in range(4):
    for j in range(4):
        ax.text(j, i, f"{cm[i, j]}\n{pct[i, j]:.0%}", ha="center", va="center",
                color="white" if pct[i, j] > 0.45 else INK)
ax.set_xticks(range(4), CLASSES)
ax.set_yticks(range(4), CLASSES)
ax.set_xlabel("Classe prédite")
ax.set_ylabel("Vraie classe")
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
ax.set_title(f"Matrice de confusion sur test ({best['name']})")
fig.text(0.02, -0.01, "Pourcentages calculés par ligne (vraie classe).", color=MUTED, fontsize=9)
save(fig, "confusion_matrix_test.png")

for k, v in res.items():
    print(k, v)
