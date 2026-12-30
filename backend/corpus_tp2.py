"""TP2 : lecture du corpus d'émotions, concordance et spécificités.

Le découpage est sensible à la casse et coupe sur les espaces, la ponctuation et
les apostrophes. La liste SEPARATEURS a été choisie pour retrouver les totaux du
TP dans iTrameur : 16831 occurrences et 3806 formes. Les guillemets courbes,
le tiret long et quelques symboles (%, #, $, @...) n'y sont pas des séparateurs.
"""
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import gammaln, logsumexp

CHEMIN = Path(__file__).resolve().parent.parent / "data" / "corpus_emotions.txt"
SEPARATEURS = ".,:;!?'\"()[]-/…*~^_&"
FORME = re.compile(r"[^\s§" + re.escape(SEPARATEURS) + "]+")


class CorpusEmotions:
    def __init__(self, chemin: Path = CHEMIN):
        texte = chemin.read_text(encoding="utf-8-sig")
        self.commentaires = []  # (partie, texte)
        self.parties = []
        for nom, contenu in re.findall(r'<partie="([^"]+)">(.*?)</partie>', texte, flags=re.S):
            self.parties.append(nom)
            self.commentaires += [(nom, c.strip()) for c in contenu.split("§") if c.strip()]
        self.occurrences = [[(m.group(), m.start(), m.end()) for m in FORME.finditer(c)]
                            for _, c in self.commentaires]
        self.freq = {p: Counter() for p in self.parties}
        for (p, _), occ in zip(self.commentaires, self.occurrences):
            self.freq[p].update(f for f, _, _ in occ)
        self.total = sum(self.freq.values(), Counter())
        self.taille = {p: sum(c.values()) for p, c in self.freq.items()}
        self.n = sum(self.taille.values())
        self.logfact = gammaln(np.arange(self.n + 1) + 1.0)
        # Petit cache : les spécificités ne changent pas tant que le corpus est le même.
        self.specificites = lru_cache(maxsize=64)(self._specificites)

    def resume(self) -> dict:
        nb = Counter(p for p, _ in self.commentaires)
        return {
            "comments": len(self.commentaires), "occurrences": self.n, "forms": len(self.total),
            "parts": [{"name": p, "comments": nb[p], "occurrences": self.taille[p],
                       "forms": len(self.freq[p])} for p in self.parties],
        }

    def chercher(self, partie, q, page, limite) -> dict:
        q = q.strip().lower()
        trouves = [{"id": i + 1, "part": p, "text": t} for i, (p, t) in enumerate(self.commentaires)
                   if (partie is None or p == partie) and q in t.lower()]
        debut = (page - 1) * limite
        return {"total": len(trouves), "page": page, "pages": max(1, -(-len(trouves) // limite)),
                "comments": trouves[debut:debut + limite]}

    def concordance(self, mot, partie, fenetre, limite) -> dict:
        """Chaque occurrence du mot avec son contexte, sans sortir du commentaire."""
        lignes = []
        for i, ((p, texte), occ) in enumerate(zip(self.commentaires, self.occurrences)):
            if partie is not None and p != partie:
                continue
            for j, (forme, debut, fin) in enumerate(occ):
                if forme != mot:
                    continue
                g = occ[max(0, j - fenetre)][1] if j > fenetre else 0
                d = occ[j + fenetre][2] if j + fenetre < len(occ) - 1 else len(texte)
                lignes.append({"comment_id": i + 1, "part": p, "left": texte[g:debut].strip(),
                               "word": forme, "right": texte[fin:d].strip()})
        return {"word": mot, "total": len(lignes), "by_part": {p: self.freq[p][mot] for p in self.parties},
                "lines": lignes[:limite]}

    def _score(self, k, F, T) -> float:
        """Loi hypergéométrique : +S = suremploi, -S = sous-emploi, S = -log10(probabilité)."""
        lf, N = self.logfact, self.n
        plus = k >= F * T / N
        x = np.arange(k, min(F, T) + 1) if plus else np.arange(max(0, F + T - N), k + 1)
        lp = (lf[F] - lf[x] - lf[F - x] + lf[N - F] - lf[T - x] - lf[N - F - T + x]
              - lf[N] + lf[T] + lf[N - T])
        s = max(0.0, float(-logsumexp(lp) / np.log(10)))
        return s if plus else -s

    def _specificites(self, partie, freq_min, limite) -> dict:
        T = self.taille[partie]
        lignes = [{"word": f, "count_in_part": self.freq[partie][f], "total": F,
                   "expected": round(F * T / self.n, 1),
                   "score": round(self._score(self.freq[partie][f], F, T), 2)}
                  for f, F in self.total.items() if F >= freq_min]
        lignes.sort(key=lambda r: (-r["score"], r["word"]))
        return {"part": partie, "min_count": freq_min, "tested_forms": len(lignes),
                "overused": [r for r in lignes if r["score"] > 0][:limite],
                "underused": [r for r in reversed(lignes) if r["score"] < 0][:limite],
                "note": "Scores recalculés en Python (loi hypergéométrique) : "
                        "ils peuvent différer de ceux d'iTrameur."}
