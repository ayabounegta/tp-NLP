// Petits composants partagés par les pages.
export const CLASSES = {
  positive: { nom: "Positif", couleur: "#257de0" },
  negative: { nom: "Négatif", couleur: "#f47230" },
  ambiguous: { nom: "Ambigu", couleur: "#00b894" },
  neutral: { nom: "Neutre", couleur: "#f2a600" },
};
export const PARTIES = { joy: "Joie", sadness: "Tristesse", anger: "Colère", fear: "Peur" };

export const nombre = (n) => n.toLocaleString("fr-FR");
export const decimal = (x, d = 3) => x.toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });

export function Carte({ titre, children, className = "" }) {
  return (
    <section className={`carte ${className}`}>
      {titre && <h2>{titre}</h2>}
      {children}
    </section>
  );
}

export function Chiffre({ valeur, nom }) {
  return (
    <div className="chiffre">
      <strong>{valeur}</strong>
      <span>{nom}</span>
    </div>
  );
}

export function Erreur({ error }) {
  return error ? <p className="erreur" role="alert">{error.message}</p> : null;
}

// Affiche le chargement, l'erreur, ou le contenu.
// strict : cache les anciennes données pendant le chargement des nouvelles.
export function Donnees({ etat, strict = false, children }) {
  if (etat.error) return <Erreur error={etat.error} />;
  if (!etat.data || (strict && etat.loading)) return <p className="aide" role="status">Chargement…</p>;
  return children(etat.data);
}

// Barres horizontales : [{ nom, valeur, texte, couleur }]
export function Barres({ lignes, label }) {
  const max = Math.max(...lignes.map((l) => Math.abs(l.valeur)), 1e-9);
  return (
    <ul className="barres" aria-label={label}>
      {lignes.map((l) => (
        <li key={l.nom} title={`${l.nom} : ${l.texte}`}>
          <span className="barre-nom">{l.nom}</span>
          <span className="barre-piste">
            <span className="barre" style={{ width: `${(100 * Math.abs(l.valeur)) / max}%`, background: l.couleur ?? "#257de0" }} />
          </span>
          <span className="barre-valeur">{l.texte}</span>
        </li>
      ))}
    </ul>
  );
}

export function ChoixPartie({ value, onChange, toutes = true }) {
  return (
    <label>
      Partie
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {toutes && <option value="">Toutes</option>}
        {Object.entries(PARTIES).map(([id, nom]) => <option key={id} value={id}>{nom} ({id})</option>)}
      </select>
    </label>
  );
}

// Zone de texte + bouton, utilisée par deux pages.
export function SaisieTexte({ texte, setTexte, envoyer, chargement, bouton, exemples, max }) {
  return (
    <form onSubmit={(e) => { e.preventDefault(); envoyer(texte); }}>
      <label htmlFor="texte">Texte en anglais</label>
      <textarea id="texte" rows="4" value={texte} onChange={(e) => setTexte(e.target.value)}
        placeholder="Écris une phrase en anglais…" />
      <div className="ligne">
        <button disabled={chargement}>{chargement ? "Analyse…" : bouton}</button>
        {max && <span className={texte.length > max ? "compteur trop" : "compteur"}>{texte.length} / {max} caractères</span>}
      </div>
      <div className="exemples">
        <span>Exemples :</span>
        {exemples.map((x) => (
          <button type="button" className="discret" key={x} onClick={() => { setTexte(x); envoyer(x); }}>{x}</button>
        ))}
      </div>
    </form>
  );
}
