"""Tests de l'API. Lancer depuis la racine : .venv\\Scripts\\python.exe backend\\test_api.py"""
import csv
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.testclient import TestClient
from scipy.stats import hypergeom

import main

erreurs = 0


def verifier(nom, obtenu, attendu=True):
    global erreurs
    ok = obtenu == attendu
    erreurs += not ok
    print("OK    " if ok else "ERREUR", nom, "" if ok else f": obtenu {obtenu!r}, attendu {attendu!r}")


with TestClient(main.app) as c:
    get = lambda url, **p: c.get(url, params=p)
    post = lambda url, t: c.post(url, json={"text": t})

    verifier("health", get("/api/health").json()["status"], "ok")
    verifier("docs", get("/docs").status_code, 200)

    s = get("/api/corpus").json()["summary"]
    verifier("occurrences", s["occurrences"], 16831)
    verifier("formes", s["forms"], 3806)
    verifier("commentaires", [p["comments"] for p in s["parts"]], [300] * 4)
    h = get("/api/concordance", word="happy").json()
    verifier("happy", (h["total"], h["by_part"]["joy"]), (67, 66))
    e = get("/api/concordance", word="enjoy").json()
    verifier("enjoy", (e["total"], e["by_part"]["joy"]), (31, 31))
    textes = {i + 1: t for i, (_, t) in enumerate(main.etat["corpus"].commentaires)}
    verifier("contextes dans un seul commentaire",
             all(l["left"] in textes[l["comment_id"]] and l["right"] in textes[l["comment_id"]] for l in h["lines"]))
    verifier("recherche", all("happy" in x["text"].lower() for x in get("/api/corpus", q="HAPPY", part="joy").json()["comments"]))
    verifier("page hors limites", get("/api/corpus", page=9999).json()["comments"], [])

    sp = get("/api/specificities", part="joy").json()
    r = next(x for x in sp["overused"] if x["word"] == "happy")
    co = main.etat["corpus"]
    ref = -hypergeom.logsf(r["count_in_part"] - 1, co.n, r["total"], co.taille["joy"]) / 2.302585092994046
    verifier("spécificité de happy = scipy", r["score"], round(float(ref), 2))
    verifier("sous-emploi négatif", all(x["score"] < 0 for x in sp["underused"]))

    m = get("/api/metrics").json()
    verifier("macro F1 test", round(m["test"]["macro_f1"], 3), 0.643)
    verifier("total de la matrice", sum(map(sum, m["test"]["confusion_matrix"])), m["test"]["test_size"])

    p = post("/api/predict", "I love this, thank you so much!").json()
    verifier("prédiction = score maximal", p["label"], max(p["scores"], key=p["scores"].get))
    verifier("quatre scores", list(p["scores"]), ["positive", "negative", "ambiguous", "neutral"])
    # L'API doit redonner les prédictions enregistrées pendant l'évaluation finale.
    with open(main.RACINE / "results" / "test_predictions.csv", encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))[:300]
    verifier("300 prédictions identiques à l'évaluation",
             sum(post("/api/predict", l["text"]).json().get("label") == l["predicted"] for l in lignes), 300)

    a = post("/api/preprocess", "I don't love [NAME]'s 2 movies!! 😂").json()
    verifier("négation gardée", a["kept_negations"], ["dont"])
    verifier("lemme", {"token": "movies", "lemma": "movie"} in a["lemmas"])
    verifier("POS sur la phrase d'origine", a["pos_tags"][0]["token"], "I")
    verifier("texte sans mot", post("/api/preprocess", "!!!").json()["tokens"], [])

    for url in ("/api/predict", "/api/preprocess"):
        verifier(f"{url} vide", post(url, "   ").status_code, 422)
        verifier(f"{url} trop long", post(url, "a" * 1001).json()["detail"], "Texte trop long : 1000 caractères au maximum.")
        verifier(f"{url} sans champ", c.post(url, json={}).status_code, 422)
    verifier("aucun mot connu", post("/api/predict", "zzqqxx").status_code, 422)
    verifier("concordance vide", get("/api/concordance", word=" ").status_code, 422)
    verifier("concordance deux mots", get("/api/concordance", word="so happy").status_code, 422)
    verifier("partie inconnue", get("/api/specificities", part="love").status_code, 422)

    cors = lambda o: c.get("/api/health", headers={"Origin": o}).headers.get("access-control-allow-origin")
    verifier("CORS frontend", cors("http://127.0.0.1:5173"), "http://127.0.0.1:5173")
    verifier("CORS autre site", cors("http://example.com"), None)

    print("\nExemples de prédictions :")
    for t in ("I love this, thank you so much!", "This is awful, I hate it.", "Why did they do that?", "The meeting is on Monday."):
        r = post("/api/predict", t).json()
        print(" ", t, "->", r["label"], r["scores"])
    print("Spécificités joy :", [(x["word"], x["score"]) for x in sp["overused"][:6]])

print("\nTout est OK" if not erreurs else f"\n{erreurs} erreur(s)")
sys.exit(bool(erreurs))
