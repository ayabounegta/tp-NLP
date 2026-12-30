"""Modèle de base à règles : petit lexique écrit à la main, sans apprentissage."""
from common import tokenize

POSITIVE = set("""love loved loves lovely like liked enjoy enjoyed good great best better nice awesome amazing
wonderful excellent perfect fantastic brilliant beautiful cute happy glad proud thanks thank thankful grateful
appreciate congrats congratulations welcome hope hopefully lol lmao haha hahaha funny hilarious fun cool win
agree sweet excited yay relief relieved impressive respect support helpful 😂 🤣 😍 😊 ❤ 👍 😁""".split())
NEGATIVE = set("""hate hated hates bad worse worst awful terrible horrible disgusting gross sad sadly sorry
unfortunately disappointed disappointing disappointment angry mad annoying annoyed stupid idiot dumb pathetic
fuck fucking shit damn ugly wrong scared afraid scary fear nervous worried embarrassing embarrassed ashamed
cry crying hurt pain lonely miss died death sucks boring trash toxic cringe disagree ugh 😢 😭 😡 😞""".split())
AMBIGUOUS = set("""wow omg surprised surprising surprisingly wonder wondering curious confused confusing why
realize realized realised apparently unexpected strange weird huh 🤔 😮 😲""".split())
NEGATIONS = {"not", "no", "never", "without", "cannot", "cant", "dont", "didnt", "isnt"}


def predict_one(cleaned: str) -> str:
    toks = tokenize(cleaned)
    pos = neg = amb = 0
    for i, t in enumerate(toks):
        # Une négation dans les 3 mots précédents inverse le sens.
        flip = any(p in NEGATIONS or p.endswith("n't") for p in toks[max(0, i - 3):i])
        if t in POSITIVE:
            pos, neg = (pos, neg + 1) if flip else (pos + 1, neg)
        elif t in NEGATIVE:
            pos, neg = (pos + 1, neg) if flip else (pos, neg + 1)
        elif t in AMBIGUOUS:
            amb += 1
    if pos != neg:
        return "positive" if pos > neg else "negative"
    if pos or amb or "?" in toks:
        return "ambiguous"
    return "neutral"


def predict(texts):
    return [predict_one(t) for t in texts]
