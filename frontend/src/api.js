// Seul endroit du site qui parle au backend.
import { useEffect, useState } from "react";

export const API = "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(message, offline = false) {
    super(message);
    this.offline = offline;
  }
}

async function appeler(chemin, options) {
  let reponse;
  try {
    reponse = await fetch(API + chemin, options);
  } catch (e) {
    if (e.name === "AbortError") throw e;
    throw new ApiError("Le backend ne répond pas. Lance start.bat, puis attends quelques secondes.", true);
  }
  const donnees = await reponse.json().catch(() => null);
  if (!reponse.ok) throw new ApiError(donnees?.detail ?? `Erreur ${reponse.status} du backend.`);
  return donnees;
}

export function get(chemin, params = {}, signal) {
  const utiles = Object.entries(params).filter(([, v]) => v !== "" && v != null);
  const q = new URLSearchParams(utiles).toString();
  return appeler(chemin + (q ? `?${q}` : ""), { signal });
}

export function post(chemin, corps) {
  return appeler(chemin, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corps),
  });
}

// Charge des données GET et les recharge quand les paramètres changent.
export function useGet(chemin, params) {
  const cle = JSON.stringify(params ?? {});
  const [etat, setEtat] = useState({ data: null, error: null, loading: true });
  useEffect(() => {
    const ctrl = new AbortController();
    setEtat((e) => ({ ...e, loading: true }));
    get(chemin, JSON.parse(cle), ctrl.signal)
      .then((data) => setEtat({ data, error: null, loading: false }))
      .catch((error) => {
        if (error.name !== "AbortError") setEtat({ data: null, error, loading: false });
      });
    return () => ctrl.abort();
  }, [chemin, cle]);
  return etat;
}
