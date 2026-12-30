"""Outils partagés : chemins, nettoyage, découpage en mots, règle des étiquettes."""
import html
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PROCESSED = DATA / "processed"
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
TEXTO = RESULTS / "textometry"
MODELS = ROOT / "models"

CLASSES = ["positive", "negative", "ambiguous", "neutral"]
SPLITS = {"train": 43410, "dev": 5426, "test": 5427}

# Les masques [NAME] et [RELIGION] deviennent des mots simples.
MASKS = {"xname": "[NAME]", "xreligion": "[RELIGION]"}

EMOJI = "\u2600-\u27bf\U0001f1e6-\U0001f1ff\U0001f300-\U0001faff"
# Un token = mot (avec apostrophe interne), nombre, ! ou ?, ou un emoji.
TOKEN_PATTERN = rf"[^\W\d_]+(?:'[^\W\d_]+)*|\d+|[!?]|[{EMOJI}]"
TOKEN_RE = re.compile(TOKEN_PATTERN)


def clean(text: str) -> str:
    """Nettoie un commentaire, sans enlever les négations ni la ponctuation utile."""
    t = html.unescape(str(text))
    t = unicodedata.normalize("NFKC", t)
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    t = re.sub(r"https?://\S+|www\.\S+", " ", t)
    t = t.replace("[NAME]", " xname ").replace("[RELIGION]", " xreligion ")
    t = re.sub(r"\b[ru]/\w+", " ", t)  # r/forum, u/utilisateur
    t = t.lower()
    t = re.sub(r"([^\W\d_])\1{2,}", r"\1\1", t)  # sooooo -> soo
    t = re.sub(r"([!?])\1+", r"\1", t)  # !!! -> !
    return re.sub(r"\s+", " ", t).strip()


def tokenize(cleaned: str) -> list[str]:
    return TOKEN_RE.findall(cleaned)


# Mots-outils retirés seulement pour les fréquences, le nuage et les co-occurrences.
_KEEP = {"cry", "fire", "serious", "interest", "sincere", "system", "bill", "amount"}
_EXTRA = set(
    "i'm i've i'll i'd you're you've you'll you'd he's she's it's we're we've we'll they're they've "
    "they'll that's there's here's what's who's let's don't doesn't didn't isn't aren't wasn't weren't "
    "can't couldn't won't wouldn't shouldn't haven't hasn't hadn't ain't dont didnt doesnt cant im ive "
    "thats its youre just like really got get gets getting did does doing don do let lot gonna yeah "
    "yes no oh ok okay u ur s t m re ve ll d".split()
)
STOPWORDS = (set(ENGLISH_STOP_WORDS) - _KEEP) | _EXTRA


def is_content(tok: str) -> bool:
    return tok[0].isalpha() and len(tok) > 1 and tok not in STOPWORDS and tok not in MASKS


def load_mapping():
    emotions = (DATA / "emotions.txt").read_text(encoding="utf-8").split()
    groups = json.loads((DATA / "sentiment_mapping.json").read_text(encoding="utf-8"))
    mapping = {e: g for g, es in groups.items() for e in es}
    mapping["neutral"] = "neutral"  # absent du fichier JSON
    missing = [e for e in emotions if e not in mapping]
    if missing:
        raise ValueError(f"Émotions sans groupe : {missing}")
    return emotions, mapping


def resolve(groups: list[str]) -> str:
    """Plusieurs étiquettes -> une seule classe.
    1. 'neutral' est ignoré si une émotion est présente ;
    2. le groupe majoritaire gagne ;
    3. en cas d'égalité : 'mixed' (mis à part, hors classification)."""
    emo = [g for g in groups if g != "neutral"]
    if not emo:
        return "neutral"
    top = Counter(emo).most_common()
    if len(top) > 1 and top[0][1] == top[1][1]:
        return "mixed"
    return top[0][0]


def load_raw(split: str) -> pd.DataFrame:
    df = pd.read_csv(DATA / f"{split}.tsv", sep="\t", header=None, quoting=3,
                     names=["text", "labels", "id"], dtype=str, keep_default_na=False)
    if len(df) != SPLITS[split]:
        raise ValueError(f"{split} : {len(df)} lignes au lieu de {SPLITS[split]}")
    return df


def load_processed(split: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / f"{split}.csv", dtype=str, keep_default_na=False)


def save_json(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
