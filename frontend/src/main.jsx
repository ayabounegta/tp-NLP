import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { get } from "./api.js";
import Classifieur from "./pages/Classifieur.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Evaluation from "./pages/Evaluation.jsx";
import Pretraitement from "./pages/Pretraitement.jsx";
import Textometrie from "./pages/Textometrie.jsx";
import "./styles.css";

const PAGES = [
  ["dashboard", "Dashboard", Dashboard],
  ["classifieur", "Classifieur en direct", Classifieur],
  ["pretraitement", "Prétraitement (TP1)", Pretraitement],
  ["textometrie", "Textométrie (TP2)", Textometrie],
  ["evaluation", "Évaluation", Evaluation],
];
const pageActuelle = () => PAGES.find(([id]) => id === window.location.hash.slice(1)) ?? PAGES[0];

function App() {
  const [[id, titre, Page], setPage] = useState(pageActuelle);
  const [menu, setMenu] = useState(false);
  const [sante, setSante] = useState(null); // null = pas encore vérifié, false = éteint

  useEffect(() => {
    const changer = () => { setPage(pageActuelle()); setMenu(false); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", changer);
    return () => window.removeEventListener("hashchange", changer);
  }, []);

  // Vérifie régulièrement si le backend est allumé.
  useEffect(() => {
    const verifier = () => get("/api/health").then(setSante, () => setSante(false));
    verifier();
    const minuteur = setInterval(verifier, 5000);
    return () => clearInterval(minuteur);
  }, []);

  useEffect(() => { document.title = `${titre} – TP de NLP`; }, [titre]);

  return (
    <div className="app">
      <header className="barre-laterale">
        <div className="marque">
          <span>TP de NLP</span>
          <button className="menu-bouton" aria-expanded={menu} aria-controls="menu" onClick={() => setMenu(!menu)}>Menu</button>
        </div>
        <nav id="menu" className={menu ? "ouvert" : ""} aria-label="Menu principal">
          {PAGES.map(([p, nom]) => (
            <a key={p} href={`#${p}`} aria-current={p === id ? "page" : undefined}>{nom}</a>
          ))}
          <p className="statut">
            <span className={`point ${sante ? "vert" : sante === false ? "rouge" : ""}`} />
            {sante ? "Backend connecté" : sante === false ? "Backend éteint" : "Connexion…"}
          </p>
        </nav>
      </header>
      <main>
        <h1>{titre}</h1>
        {sante === false && (
          <div className="hors-ligne" role="alert">
            <strong>Le backend est éteint.</strong> Le site ne peut pas afficher de données.
            Lance <code>start.bat</code> à la racine du projet : la page se rechargera toute seule.
          </div>
        )}
        {/* La clé change quand le backend revient : la page recharge ses données. */}
        <Page key={`${id}-${sante === false}`} max={sante?.max_text_length} />
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
