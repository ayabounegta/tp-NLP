"""Étape 5a : entraînement sur train, comparaison et choix sur dev. Ne lit jamais test."""
import os
import time

import joblib
from joblib import Parallel, delayed
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.naive_bayes import ComplementNB, MultinomialNB
from sklearn.svm import LinearSVC

import rules
from common import CLASSES, MODELS, RESULTS, TOKEN_PATTERN, load_processed, save_json
from sklearn.pipeline import make_pipeline


def usable(split):
    df = load_processed(split)
    return df[df["usable"] == "True"]


def make_vectorizer(ngrams):
    return TfidfVectorizer(lowercase=False, token_pattern=TOKEN_PATTERN, ngram_range=(1, ngrams),
                           min_df=2, sublinear_tf=True)


def make_classifier(family, p):
    if family == "Naive Bayes":
        return {"multinomial": MultinomialNB, "complement": ComplementNB}[p["type"]](alpha=p["alpha"])
    return LinearSVC(C=p["C"], class_weight=p["class_weight"], random_state=0)


def scores(y, pred):
    report = classification_report(y, pred, labels=CLASSES, output_dict=True, zero_division=0)
    return {"macro_f1": round(f1_score(y, pred, average="macro", labels=CLASSES), 4),
            "accuracy": round(accuracy_score(y, pred), 4),
            "per_class": {c: {k: round(v, 4) for k, v in report[c].items()} for c in CLASSES},
            "confusion_matrix": confusion_matrix(y, pred, labels=CLASSES).tolist()}


def vectorize(ngrams, tr, dv):
    vec = make_vectorizer(ngrams)
    return ngrams, (vec, vec.fit_transform(tr["clean"]), vec.transform(dv["clean"]))


def run(family, p, features, y_tr, y_dv):
    """Entraîne un classifieur sur un TF-IDF déjà calculé (appris sur train seulement)."""
    vec, X_tr, X_dv = features[p["ngrams"]]
    t = time.time()
    clf = make_classifier(family, p).fit(X_tr, y_tr)
    s = scores(y_dv, clf.predict(X_dv))
    return {"model": family, "params": p, "seconds": round(time.time() - t, 2), **s}, make_pipeline(vec, clf)


if __name__ == "__main__":
    tr, dv = usable("train"), usable("dev")
    grid = [("Naive Bayes", {"type": t, "alpha": a, "ngrams": n})
            for t in ("multinomial", "complement") for a in (0.1, 0.3, 1.0, 3.0, 10.0) for n in (1, 2)]
    grid += [("Linear SVM", {"C": c, "class_weight": w, "ngrams": n})
             for c in (0.05, 0.1, 0.3, 1.0) for w in (None, "balanced") for n in (1, 2)]
    jobs = max(1, min(6, (os.cpu_count() or 2) // 2))
    pool = Parallel(n_jobs=jobs, prefer="threads")
    features = dict(pool(delayed(vectorize)(n, tr, dv) for n in (1, 2)))
    out = pool(delayed(run)(f, p, features, tr["sentiment"], dv["sentiment"]) for f, p in grid)

    majority = tr["sentiment"].mode()[0]
    results = {"classes": CLASSES, "train_size": len(tr), "dev_size": len(dv),
               "majority_reference": {"class": majority, **scores(dv["sentiment"], [majority] * len(dv))},
               "best_per_family": {"Rules": {"model": "Rules", "params": {},
                                             **scores(dv["sentiment"], rules.predict(dv["clean"]))}},
               "grid": [{k: r[k] for k in ("model", "params", "macro_f1", "accuracy", "seconds")} for r, _ in out]}
    best_models = {}
    for fam in ("Naive Bayes", "Linear SVM"):
        r, m = max((x for x in out if x[0]["model"] == fam), key=lambda x: x[0]["macro_f1"])
        results["best_per_family"][fam], best_models[fam] = r, m
    chosen = max(results["best_per_family"], key=lambda k: results["best_per_family"][k]["macro_f1"])
    results["chosen"] = chosen
    MODELS.mkdir(exist_ok=True)
    joblib.dump({"name": chosen, "model": best_models.get(chosen)}, MODELS / "best_model.joblib")
    save_json(results, RESULTS / "dev_metrics.json")

    print("majorité:", results["majority_reference"]["macro_f1"], results["majority_reference"]["accuracy"])
    for g in sorted(results["grid"], key=lambda g: -g["macro_f1"]):
        print(g)
    for k, r in results["best_per_family"].items():
        print(k, r["params"], "F1", r["macro_f1"], "acc", r["accuracy"],
              {c: r["per_class"][c]["f1-score"] for c in CLASSES})
    print("Choisi sur dev :", chosen)
