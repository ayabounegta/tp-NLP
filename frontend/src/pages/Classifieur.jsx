import { useState } from "react";
import { post } from "../api.js";
import { Carte, CLASSES, decimal, Erreur, SaisieTexte } from "../ui.jsx";

const EXEMPLES = ["I love this, thank you so much!", "This is awful, I hate it.", "Why did they do that?", "The meeting is on Monday."];

export default function Classifieur({ max }) {
  const [texte, setTexte] = useState("");
  const [r, setR] = useState(null);
  const [erreur, setErreur] = useState(null);
  const [chargement, setChargement] = useState(false);

  async function envoyer(text) {
    setChargement(true);
    setErreur(null);
    try {
      setR({ ...(await post("/api/predict", { text })), texte: text });
    } catch (e) {
      setR(null);
      setErreur(e);
    } finally {
      setChargement(false);
    }
  }

  const ordre = r ? Object.entries(r.scores).sort((a, b) => b[1] - a[1]) : [];
  const echelle = Math.max(...ordre.map(([, s]) => Math.abs(s)), 1);
  return (
    <>
      <p className="intro">Écris une phrase en anglais. Le SVM choisit une classe parmi quatre : positif, négatif, ambigu ou neutre.</p>
      <Carte>
        <SaisieTexte {...{ texte, setTexte, envoyer, chargement, max }} bouton="Classer" exemples={EXEMPLES} />
        <Erreur error={erreur} />
      </Carte>
      {r && (
        <Carte titre="Résultat">
          <p className="citation">« {r.texte} »</p>
          <p className="verdict" aria-live="polite">
            <span className="pastille" style={{ background: CLASSES[r.label].couleur }} />{CLASSES[r.label].nom}
          </p>
          <ul className="scores" aria-label="Score de décision de chaque classe">
            {ordre.map(([c, s]) => (
              <li key={c}>
                <span>{CLASSES[c].nom}</span>
                <span className="axe">
                  <span className="score" style={{
                    background: CLASSES[c].couleur, width: `${(50 * Math.abs(s)) / echelle}%`,
                    [s >= 0 ? "left" : "right"]: "50%",
                  }} />
                </span>
                <span className="num">{s > 0 ? "+" : ""}{decimal(s, 2)}</span>
              </li>
            ))}
          </ul>
          <p className="aide">
            Ce sont des <strong>scores de décision</strong>, pas des probabilités. Le trait au milieu vaut 0.
            Le score le plus grand gagne, même s'il est négatif : dans ce cas, le modèle hésite.
          </p>
          <p className="aide">Texte lu par le modèle : <code>{r.cleaned}</code></p>
        </Carte>
      )}
    </>
  );
}
