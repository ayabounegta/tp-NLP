import { useState } from "react";
import { useGet } from "../api.js";
import { Barres, Carte, Chiffre, ChoixPartie, decimal, Donnees, nombre, PARTIES } from "../ui.jsx";

const VUES = { corpus: "Corpus", concordance: "Concordance", specificites: "Spécificités" };

export default function Textometrie() {
  const [vue, setVue] = useState("corpus");
  return (
    <>
      <p className="intro">Quatre parties, une par émotion. On cherche quels mots les distinguent et dans quels contextes ils apparaissent.</p>
      <div className="onglets">
        {Object.entries(VUES).map(([id, nom]) => (
          <button key={id} className={vue === id ? "" : "discret"} aria-pressed={vue === id} onClick={() => setVue(id)}>{nom}</button>
        ))}
      </div>
      {vue === "corpus" && <Corpus />}
      {vue === "concordance" && <Concordance />}
      {vue === "specificites" && <Specificites />}
    </>
  );
}

function Corpus() {
  const [saisie, setSaisie] = useState("");
  const [f, setF] = useState({ q: "", part: "", page: 1 });
  const etat = useGet("/api/corpus", f);
  return (
    <Donnees etat={etat}>
      {(d) => (
        <>
          <div className="chiffres">
            <Chiffre valeur={nombre(d.summary.comments)} nom="commentaires" />
            <Chiffre valeur={nombre(d.summary.occurrences)} nom="occurrences" />
            <Chiffre valeur={nombre(d.summary.forms)} nom="formes différentes" />
          </div>
          <Carte titre="Occurrences par partie">
            <Barres label="Occurrences par partie" lignes={d.summary.parts.map((p) => ({ nom: PARTIES[p.name], valeur: p.occurrences, texte: nombre(p.occurrences) }))} />
          </Carte>
          <Carte titre="Chercher dans les commentaires">
            <form className="filtres" onSubmit={(e) => { e.preventDefault(); setF({ ...f, q: saisie.trim(), page: 1 }); }}>
              <label>Texte à chercher<input value={saisie} maxLength="100" onChange={(e) => setSaisie(e.target.value)} placeholder="happy" /></label>
              <ChoixPartie value={f.part} onChange={(part) => setF({ ...f, part, page: 1 })} />
              <button>Chercher</button>
            </form>
            <p className="aide" aria-live="polite">{nombre(d.total)} commentaire{d.total > 1 ? "s" : ""} trouvé{d.total > 1 ? "s" : ""}. Certains sont vulgaires : ils viennent de Reddit.</p>
            <ul className="commentaires">
              {d.comments.map((c) => <li key={c.id}><span className="etiquette">{PARTIES[c.part]}</span>{c.text}</li>)}
            </ul>
            {d.pages > 1 && (
              <div className="ligne">
                <button className="discret" disabled={f.page <= 1} onClick={() => setF({ ...f, page: f.page - 1 })}>Précédent</button>
                <span>Page {d.page} sur {d.pages}</span>
                <button className="discret" disabled={f.page >= d.pages} onClick={() => setF({ ...f, page: f.page + 1 })}>Suivant</button>
              </div>
            )}
          </Carte>
        </>
      )}
    </Donnees>
  );
}

function Concordance() {
  const [saisie, setSaisie] = useState("happy");
  const [f, setF] = useState({ word: "happy", part: "", window: 6 });
  const etat = useGet("/api/concordance", f);
  return (
    <Carte titre="Concordance">
      <p className="aide">Chaque ligne montre le mot dans son contexte, sans sortir du commentaire. Les majuscules comptent : « Happy » et « happy » sont deux formes.</p>
      <form className="filtres" onSubmit={(e) => { e.preventDefault(); setF({ ...f, word: saisie.trim() || " " }); }}>
        <label>Mot<input value={saisie} maxLength="50" onChange={(e) => setSaisie(e.target.value)} /></label>
        <ChoixPartie value={f.part} onChange={(part) => setF({ ...f, part })} />
        <label>Mots de contexte
          <select value={f.window} onChange={(e) => setF({ ...f, window: Number(e.target.value) })}>
            {[3, 6, 10, 15].map((n) => <option key={n}>{n}</option>)}
          </select>
        </label>
        <button>Chercher</button>
      </form>
      <Donnees etat={etat} strict>
        {(d) => (
          <>
            <p aria-live="polite"><strong>{nombre(d.total)}</strong> occurrence{d.total > 1 ? "s" : ""} de « {d.word} »
              {f.part ? ` dans la partie ${PARTIES[f.part]}` : ""}.
              {d.total > d.lines.length && ` Les ${d.lines.length} premières sont affichées.`}</p>
            {d.total > 0 && (
              <>
                {!f.part && <Barres label="Occurrences par partie" lignes={Object.entries(d.by_part).map(([p, n]) => ({ nom: PARTIES[p], valeur: n, texte: nombre(n) }))} />}
                <div className="concordance" role="table" aria-label="Lignes de concordance">
                  {d.lines.map((l, i) => (
                    <div role="row" key={i}>
                      <span role="cell" className="etiquette">{PARTIES[l.part]}</span>
                      <span role="cell" className="gauche">{l.left}</span>
                      <strong role="cell">{l.word}</strong>
                      <span role="cell" className="droite">{l.right}</span>
                    </div>
                  ))}
                </div>
              </>
            )}
          </>
        )}
      </Donnees>
    </Carte>
  );
}

function Specificites() {
  const [f, setF] = useState({ part: "joy", min_count: 5 });
  const etat = useGet("/api/specificities", f);
  const lignes = (l, couleur) => l.map((x) => ({
    nom: x.word, valeur: x.score, couleur, texte: `${x.score > 0 ? "+" : ""}${decimal(x.score, 1)} (${x.count_in_part} sur ${x.total})`,
  }));
  return (
    <>
      <Carte titre="Spécificités">
        <p className="aide">Un mot est spécifique s'il apparaît beaucoup plus, ou beaucoup moins, que prévu par le hasard dans une partie. Plus le score est loin de 0, plus l'écart est surprenant.</p>
        <div className="filtres">
          <ChoixPartie toutes={false} value={f.part} onChange={(part) => setF({ ...f, part })} />
          <label>Fréquence minimale
            <select value={f.min_count} onChange={(e) => setF({ ...f, min_count: Number(e.target.value) })}>
              {[2, 5, 10, 20].map((n) => <option key={n}>{n}</option>)}
            </select>
          </label>
        </div>
      </Carte>
      <Donnees etat={etat} strict>
        {(d) => (
          <>
            <div className="deux">
              <Carte titre="Mots suremployés"><Barres label="Mots suremployés" lignes={lignes(d.overused, "#257de0")} /></Carte>
              <Carte titre="Mots sous-employés"><Barres label="Mots sous-employés" lignes={lignes(d.underused, "#f47230")} /></Carte>
            </div>
            <p className="aide">Entre parenthèses : occurrences dans la partie, sur le total du corpus. {d.note}</p>
          </>
        )}
      </Donnees>
    </>
  );
}
