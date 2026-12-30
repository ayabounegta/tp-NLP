"""TP1 : étapes de prétraitement, reprises du notebook TP_NLP.ipynb.

Attention : ces étapes sont pédagogiques. Le classifieur (TP2) utilise un autre
nettoyage, celui de l'entraînement : la fonction clean() de src/common.py.
"""
import re
from threading import Lock

import spacy
from spacy.lang.en.stop_words import STOP_WORDS
from spacy.tokens import Doc

from common import EMOJI

BALISE = r"\[[A-Z]+\]"
BRUIT = {
    "URL": r"https?://\S+|www\.\S+",
    "Balises [NAME], [RELIGION]...": BALISE,
    "Liens Reddit (r/..., u/...)": r"\b[ru]/\w+",
    "Emojis": f"[{EMOJI}]",
    "Nombres": r"\d+",
    "Ponctuation et symboles": rf"[^\w\s{EMOJI}]",
    "Mots en MAJUSCULES": r"\b[A-Z]{2,}\b",
    "Lettres répétées (sooo)": r"([^\W\d_])\1{2,}",
}
NEGATIONS = set("not no never nor neither none nothing nobody cannot "
                "dont doesnt didnt isnt arent wasnt werent cant couldnt wont wouldnt "
                "shouldnt havent hasnt hadnt aint".split())
CONTRACTIONS = set("im ive ill id youre youve youll youd hes shes its were weve theyre theyve "
                   "theyll thats theres heres whats whos lets".split())
MOTS_VIDES = (STOP_WORDS | CONTRACTIONS) - NEGATIONS

POS_FR = {"NOUN": "nom", "PRON": "pronom", "PUNCT": "ponctuation", "VERB": "verbe", "AUX": "auxiliaire",
          "ADJ": "adjectif", "ADV": "adverbe", "ADP": "préposition", "DET": "déterminant",
          "PART": "particule", "PROPN": "nom propre", "SCONJ": "conjonction de subordination",
          "CCONJ": "conjonction de coordination", "X": "autre / inconnu", "INTJ": "interjection",
          "NUM": "nombre", "SYM": "symbole"}


def nettoyer(texte: str) -> str:
    t = texte.replace("’", "'").replace("‘", "'")
    t = re.sub(r"https?://\S+|www\.\S+", " ", t)
    t = re.sub(BALISE, " ", t)
    t = re.sub(r"\b[ru]/\w+", " ", t)
    t = t.lower().replace("'", "")
    return re.sub(r"[\W\d_]+", " ", t).strip()


def trouver_bruit(texte: str) -> list[dict]:
    sans_balises = re.sub(BALISE, " ", texte)
    res = []
    for nom, motif in BRUIT.items():
        trouves = [m.group() for m in re.finditer(motif, texte if motif == BALISE else sans_balises)]
        if trouves:
            res.append({"type": nom, "count": len(trouves), "examples": list(dict.fromkeys(trouves))[:8]})
    return res


class Pretraitement:
    def __init__(self):
        self.nlp = spacy.load("en_core_web_sm")
        self.verrou = Lock()  # une seule analyse spaCy à la fois

    def analyser(self, texte: str) -> dict:
        propre = nettoyer(texte)
        tokens = propre.split()
        with self.verrou:
            # Étiquettes sur la phrase d'origine ; lemmes sur nos tokens, avec leur contexte.
            original = self.nlp(texte)
            doc = self.nlp(Doc(self.nlp.vocab, words=tokens)) if tokens else []
        return {
            "original": texte,
            "noise": trouver_bruit(texte),
            "cleaned": propre,
            "tokens": tokens,
            "removed_stop_words": [t for t in tokens if t in MOTS_VIDES],
            "without_stop_words": [t for t in tokens if t not in MOTS_VIDES],
            "kept_negations": [t for t in tokens if t in NEGATIONS],
            "lemmas": [{"token": t.text, "lemma": t.lemma_.lower()} for t in doc if t.text not in MOTS_VIDES],
            "pos_tags": [{"token": t.text, "pos": t.pos_, "label": POS_FR.get(t.pos_, t.pos_), "tag": t.tag_}
                         for t in original if not t.is_space],
        }
