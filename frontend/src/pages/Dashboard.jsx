import { useGet } from "../api.js";
import { Barres, Carte, Chiffre, CLASSES, decimal, Donnees, nombre, PARTIES } from "../ui.jsx";

export default function Dashboard() {
  const metrics = useGet("/api/metrics");
  const corpus = useGet("/api/corpus", { limit: 1 });
  return (
    <>
      <p className="intro">
        Ce site présente deux TP sur des commentaires Reddit en anglais, issus du corpus GoEmotions :
        préparer les textes, les explorer, puis deviner leur sentiment.
      </p>
      <Donnees etat={metrics}>
        {(m) => {
          const p = m.preprocessing;
          return (
            <>
              <div className="chiffres">
                <Chiffre valeur={nombre(p.train.rows + p.dev.rows + p.test.rows)} nom="commentaires GoEmotions" />
                <Chiffre valeur={decimal(m.test.macro_f1)} nom={"macro F1 sur test (SVM linéaire)"} />
                <Chiffre valeur={decimal(m.test.accuracy)} nom="exactitude sur test" />
              </div>
              <Carte titre="Les classes d'entraînement">
                <p className="aide">
                  Le modèle a appris sur {nombre(m.train_size)} commentaires. Les classes ne sont pas équilibrées :
                  c'est pourquoi on utilise le macro F1, qui donne le même poids à chaque classe.
                </p>
                <Barres label="Commentaires par classe" lignes={m.classes.map((c) => ({
                  nom: CLASSES[c].nom, couleur: CLASSES[c].couleur,
                  valeur: p.train.classes[c], texte: nombre(p.train.classes[c]),
                }))} />
              </Carte>
            </>
          );
        }}
      </Donnees>
      <Carte titre="Le corpus de textométrie (TP2)">
        <Donnees etat={corpus}>
          {({ summary: s }) => (
            <>
              <p className="aide">
                {nombre(s.comments)} commentaires, {nombre(s.occurrences)} occurrences et {nombre(s.forms)} formes
                différentes, répartis en {s.parts.length} émotions.
              </p>
              <div className="tableau">
                <table>
                  <thead><tr><th>Partie</th><th className="num">Commentaires</th><th className="num">Occurrences</th><th className="num">Formes</th></tr></thead>
                  <tbody>
                    {s.parts.map((x) => (
                      <tr key={x.name}><td>{PARTIES[x.name]}</td><td className="num">{nombre(x.comments)}</td>
                        <td className="num">{nombre(x.occurrences)}</td><td className="num">{nombre(x.forms)}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </Donnees>
      </Carte>
    </>
  );
}
