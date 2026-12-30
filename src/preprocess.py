"""Étape 3 : nettoyage et passage de 28 étiquettes à 4 classes."""
from common import CLASSES, PROCESSED, RESULTS, SPLITS, clean, load_mapping, load_raw, resolve, save_json

emotions, mapping = load_mapping()
PROCESSED.mkdir(parents=True, exist_ok=True)

frames = {}
for split in SPLITS:
    df = load_raw(split)
    names = df["labels"].map(lambda s: [emotions[int(i)] for i in s.split(",")])
    df["emotions"] = names.map(",".join)
    df["groups"] = names.map(lambda es: ",".join(sorted({mapping[e] for e in es})))
    df["sentiment"] = names.map(lambda es: resolve([mapping[e] for e in es]))
    df["clean"] = df["text"].map(clean)
    df["n_labels"] = names.map(len)
    frames[split] = df

# Un texte de train déjà présent dans dev ou test fausserait l'évaluation.
held_out = set(frames["dev"]["clean"]) | set(frames["test"]["clean"])
summary = {}
for split, df in frames.items():
    df["leak"] = (df["clean"].isin(held_out) if split == "train" else False)
    df["usable"] = (df["sentiment"] != "mixed") & (df["clean"] != "") & ~df["leak"].astype(bool)
    df.to_csv(PROCESSED / f"{split}.csv", index=False, encoding="utf-8")
    use = df[df["usable"]]
    summary[split] = {
        "rows": len(df),
        "multi_label": int((df["n_labels"] > 1).sum()),
        "multi_label_same_group": int(((df["n_labels"] > 1) & ~df["groups"].str.contains(",")).sum()),
        "mixed_excluded": int((df["sentiment"] == "mixed").sum()),
        "empty_after_cleaning": int((df["clean"] == "").sum()),
        "train_text_seen_in_dev_or_test": int(df["leak"].sum()),
        "usable": len(use),
        "classes": {c: int((use["sentiment"] == c).sum()) for c in CLASSES},
    }
save_json(summary, RESULTS / "preprocessing.json")

for split, s in summary.items():
    print(split, s)
