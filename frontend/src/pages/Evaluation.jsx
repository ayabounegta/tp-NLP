import { useGet } from "../api.js";
import { Barres, Carte, Chiffre, CLASSES, decimal, Donnees, nombre } from "../ui.jsx";

const NOMS = { Rules: "Règles", "Naive Bayes": "Naive Bayes", "Linear SVM": "SVM linéaire" };

export default function Evaluation() {
  return <Donnees etat={useGet("/api/metrics")}>{(m) => <Resultats m={m} />}</Donnees>;
}

function Resultats({ m }) {
  const t = m.test;
  const modeles = [{ nom: "Toujours « positif »", ...m.majority_reference }, ...m.dev.map((d) => ({ ...d, nom: NOMS[d.model] }))];
  return (
    <>
      <p className="intro">Les modèles sont comparés sur dev. Le meilleur est ensuite évalué une seule fois sur test. Ces résultats sont enregistrés : rien n'est recalculé ici.</p>
      <Carte titre="Comparaison sur dev">
        <p className="aide">Macro F1 sur {nombre(m.dev_size)} commentaires. Modèle choisi : <strong>{NOMS[m.chosen]}</strong>.</p>
        <Barres label="Macro F1 sur dev" lignes={modeles.map((x) => ({
          nom: x.nom, valeur: x.macro_f1, texte: decimal(x.macro_f1), couleur: x.model === m.chosen ? "#257de0" : "#9aa7b5",
        }))} />
      </Carte>
      <h2>Résultat final sur test ({NOMS[t.model]})</h2>
      <div className="chiffres">
        <Chiffre valeur={decimal(t.macro_f1)} nom={`macro F1 (intervalle à 95 % : ${decimal(t.macro_f1_ci95[0])} à ${decimal(t.macro_f1_ci95[1])})`} />
        <Chiffre valeur={decimal(t.accuracy)} nom="exactitude" />
        <Chiffre valeur={nombre(t.test_size)} nom="commentaires de test" />
      </div>
      <Carte titre="Matrice de confusion">
        <p className="aide">Chaque ligne est la vraie classe, chaque colonne la classe prédite. La diagonale montre les bonnes réponses.</p>
        <div className="tableau">
          <table className="matrice">
            <thead><tr><th>Vraie classe</th>{t.classes.map((c) => <th key={c} scope="col">{CLASSES[c].nom}</th>)}</tr></thead>
            <tbody>
              {t.confusion_matrix.map((ligne, i) => {
                const total = ligne.reduce((a, b) => a + b, 0);
                return (
                  <tr key={i}>
                    <th scope="row">{CLASSES[t.classes[i]].nom}</th>
                    {ligne.map((n, j) => {
                      const part = n / total;
                      return (
                        <td key={j} style={{ background: `color-mix(in oklab, #1b64be ${Math.round(100 * part)}%, #f4f9ff)`, color: part > 0.45 ? "#fff" : "#191919" }}
                          title={`Vraie classe : ${CLASSES[t.classes[i]].nom}, prédite : ${CLASSES[t.classes[j]].nom}`}>
                          <strong>{nombre(n)}</strong><small>{Math.round(100 * part)} %</small>
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="aide">Pourcentages calculés par ligne.</p>
      </Carte>
      <Carte titre="Résultats par classe">
        <div className="tableau">
          <table>
            <thead><tr><th>Classe</th><th className="num">Précision</th><th className="num">Rappel</th><th className="num">F1</th><th className="num">Commentaires</th></tr></thead>
            <tbody>
              {t.classes.map((c) => {
                const x = t.per_class[c];
                return <tr key={c}><td>{CLASSES[c].nom}</td><td className="num">{decimal(x.precision)}</td><td className="num">{decimal(x.recall)}</td>
                  <td className="num">{decimal(x["f1-score"])}</td><td className="num">{nombre(x.support)}</td></tr>;
              })}
            </tbody>
          </table>
        </div>
        <p className="aide">Limite : {nombre(t.mixed.size)} commentaires de test, partagés à égalité entre plusieurs classes, ne sont pas comptés.</p>
      </Carte>
    </>
  );
}
