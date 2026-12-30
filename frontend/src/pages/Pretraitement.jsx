import { useState } from "react";
import { post } from "../api.js";
import { Carte, Erreur, SaisieTexte } from "../ui.jsx";

const EXEMPLES = ["I don't love [NAME]'s 2 movies!! 😂", "The kids were running because they saw a better game.", "You're not so smart, LOL."];
const Mots = ({ mots, vide = "Aucun", classe = () => "" }) =>
  mots.length ? <div className="mots">{mots.map((m, i) => <span key={i} className={classe(m)}>{m}</span>)}</div> : <p className="aide">{vide}</p>;

export default function Pretraitement({ max }) {
  const [texte, setTexte] = useState("");
  const [r, setR] = useState(null);
  const [erreur, setErreur] = useState(null);
  const [chargement, setChargement] = useState(false);

  async function envoyer(text) {
    setChargement(true);
    setErreur(null);
    try {
      setR(await post("/api/preprocess", { text }));
    } catch (e) {
      setR(null);
      setErreur(e);
    } finally {
      setChargement(false);
    }
  }

  return (
    <>
      <p className="intro">Écris une phrase en anglais et regarde comment chaque étape du TP1 la transforme.</p>
      <Carte>
        <SaisieTexte {...{ texte, setTexte, envoyer, chargement, max }} bouton="Analyser" exemples={EXEMPLES} />
        <Erreur error={erreur} />
      </Carte>
      {r && (
        <>
          <Carte titre="1. Texte brut et bruit">
            <p className="citation">{r.original}</p>
            {r.noise.length ? (
              <ul>{r.noise.map((b) => <li key={b.type}>{b.type} : <strong>{b.count}</strong> <span className="aide">({b.examples.join("  ")})</span></li>)}</ul>
            ) : <p className="aide">Aucun bruit trouvé.</p>}
          </Carte>
          <Carte titre="2. Minuscules, sans ponctuation ni chiffres">
            <p className="citation">{r.cleaned || "Il ne reste rien après le nettoyage."}</p>
          </Carte>
          <Carte titre="3. Tokens">
            <p className="aide">Le texte est coupé en {r.tokens.length} mot{r.tokens.length > 1 ? "s" : ""}.</p>
            <Mots mots={r.tokens} />
          </Carte>
          <Carte titre="4. Mots vides retirés">
            <p className="aide">Mots retirés, car ils portent peu de sens :</p>
            <Mots mots={r.removed_stop_words} classe={() => "retire"} />
            <p className="aide">Mots gardés. Les négations sont entourées : sans elles, le sens serait inversé.</p>
            <Mots mots={r.without_stop_words} classe={(m) => (r.kept_negations.includes(m) ? "negation" : "")} />
          </Carte>
          <Carte titre="5. Lemmes">
            <p className="aide">Chaque mot est remplacé par sa forme du dictionnaire.</p>
            {r.lemmas.length ? (
              <div className="mots">{r.lemmas.map((l, i) => (
                <span key={i}>{l.token === l.lemma ? l.token : <>{l.token} → <strong>{l.lemma}</strong></>}</span>
              ))}</div>
            ) : <p className="aide">Aucun</p>}
          </Carte>
          <Carte titre="6. Étiquettes grammaticales (POS)">
            <p className="aide">Calculées par spaCy sur la phrase d'origine, car le contexte aide à choisir. spaCy peut se tromper.</p>
            <div className="tableau">
              <table>
                <thead><tr><th>Mot</th><th>POS</th><th>Catégorie</th></tr></thead>
                <tbody>{r.pos_tags.map((t, i) => <tr key={i}><td>{t.token}</td><td><code>{t.pos}</code></td><td>{t.label}</td></tr>)}</tbody>
              </table>
            </div>
          </Carte>
        </>
      )}
    </>
  );
}
