"""API REST des deux TP de NLP. Documentation automatique : http://127.0.0.1:8000/docs"""
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

RACINE = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True  # n'écrit rien dans src/
sys.path.insert(0, str(RACINE / "src"))

import joblib
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from common import CLASSES, clean  # même nettoyage que pendant l'entraînement
from corpus_tp2 import FORME, CorpusEmotions
from pretraitement_tp1 import Pretraitement

LONGUEUR_MAX = 1000
FRONTEND = ["http://127.0.0.1:5173", "http://localhost:5173"]
etat = {}


def lire_json(nom):
    return json.loads((RACINE / "results" / nom).read_text(encoding="utf-8"))


@asynccontextmanager
async def demarrage(app: FastAPI):
    """Tout est chargé une seule fois, au démarrage. Rien n'est réentraîné."""
    sauvegarde = joblib.load(RACINE / "models" / "best_model.joblib")
    etat["nom_modele"], etat["modele"] = sauvegarde["name"], sauvegarde["model"]
    dev, test = lire_json("dev_metrics.json"), lire_json("test_metrics.json")
    etat["metrics"] = {
        "classes": dev["classes"], "chosen": dev["chosen"], "train_size": dev["train_size"],
        "dev_size": dev["dev_size"], "majority_reference": dev["majority_reference"],
        "dev": list(dev["best_per_family"].values()), "test": test,
        "preprocessing": lire_json("preprocessing.json"),
    }
    etat["corpus"] = CorpusEmotions()
    etat["pretraitement"] = Pretraitement()
    yield
    etat.clear()


app = FastAPI(title="API des TP de NLP", version="1.0", lifespan=demarrage)
app.add_middleware(CORSMiddleware, allow_origins=FRONTEND, allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type"])


@app.exception_handler(RequestValidationError)
async def erreur_validation(request: Request, exc: RequestValidationError):
    """Transforme les erreurs techniques en un message simple en français."""
    e = exc.errors()[0]
    champ, ctx = str(e["loc"][-1]), e.get("ctx", {})
    message = {
        "missing": f"Le champ « {champ} » est obligatoire.",
        "string_too_long": f"Texte trop long : {ctx.get('max_length')} caractères au maximum.",
        "string_too_short": f"Le champ « {champ} » est vide.",
        "json_invalid": "Le contenu envoyé n'est pas un JSON valide.",
    }.get(e["type"], f"Valeur incorrecte pour « {champ} ».")
    return JSONResponse(status_code=422, content={"detail": message})


class Texte(BaseModel):
    text: str = Field(max_length=LONGUEUR_MAX, examples=["I love this, thank you!"])


def texte_non_vide(corps: Texte) -> str:
    if not corps.text.strip():
        raise HTTPException(422, "Le texte est vide. Écris une phrase en anglais.")
    return corps.text


Partie = Literal["joy", "sadness", "anger", "fear"]


@app.get("/api/health")
def health():
    return {"status": "ok", "model": etat["nom_modele"], "max_text_length": LONGUEUR_MAX}


@app.post("/api/predict")
def predict(corps: Texte):
    texte = texte_non_vide(corps)
    propre = clean(texte)
    modele = etat["modele"]
    termes = modele[0].transform([propre]).nnz
    if termes == 0:
        raise HTTPException(422, "Le modèle ne connaît aucun mot de ce texte. Essaie une phrase en anglais.")
    brut = dict(zip(modele.classes_, modele.decision_function([propre])[0]))
    scores = {c: round(float(brut[c]), 4) for c in CLASSES}
    return {"label": str(modele.predict([propre])[0]), "scores": scores, "score_type": "decision_function",
            "cleaned": propre, "known_terms": int(termes),
            "note": "Scores de décision du SVM : ce ne sont pas des probabilités. Le plus grand gagne."}


@app.post("/api/preprocess")
def preprocess(corps: Texte):
    return etat["pretraitement"].analyser(texte_non_vide(corps))


@app.get("/api/metrics")
def metrics():
    return etat["metrics"]


@app.get("/api/corpus")
def corpus(part: Partie | None = None, q: Annotated[str, Query(max_length=100)] = "",
           page: Annotated[int, Query(ge=1)] = 1, limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return {"summary": etat["corpus"].resume(), **etat["corpus"].chercher(part, q, page, limit)}


@app.get("/api/concordance")
def concordance(word: Annotated[str, Query(max_length=50)], part: Partie | None = None,
                window: Annotated[int, Query(ge=1, le=20)] = 6,
                limit: Annotated[int, Query(ge=1, le=1000)] = 200):
    mot = word.strip()
    if not mot:
        raise HTTPException(422, "Écris un mot à chercher.")
    if not FORME.fullmatch(mot):
        raise HTTPException(422, "Écris un seul mot, sans espace, ponctuation ni apostrophe.")
    return etat["corpus"].concordance(mot, part, window, limit)


@app.get("/api/specificities")
def specificities(part: Partie = "joy", min_count: Annotated[int, Query(ge=1, le=100)] = 5,
                  limit: Annotated[int, Query(ge=1, le=100)] = 15):
    return etat["corpus"].specificites(part, min_count, limit)
