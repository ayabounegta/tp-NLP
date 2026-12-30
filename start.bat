@echo off
setlocal
title TP NLP
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Le dossier .venv est introuvable. Voir README_APP.md.
  pause
  exit /b 1
)
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js est introuvable. Installe-le depuis https://nodejs.org
  pause
  exit /b 1
)
if not exist "frontend\node_modules\vite" (
  echo Premiere utilisation : installation du frontend...
  pushd frontend
  call npm install --no-fund --no-audit
  popd
)
if not exist "frontend\node_modules\vite" (
  echo L'installation du frontend a echoue. Verifie ta connexion Internet.
  pause
  exit /b 1
)

rem Ne relance pas un serveur deja allume.
curl -s -f -o nul --max-time 2 http://127.0.0.1:8000/api/health
if errorlevel 1 start "TP NLP - Backend" /D "%~dp0backend" cmd /k ""%~dp0.venv\Scripts\python.exe" -B -m uvicorn main:app --host 127.0.0.1 --port 8000"
curl -s -f -o nul --max-time 2 http://127.0.0.1:5173/
if errorlevel 1 start "TP NLP - Frontend" /D "%~dp0frontend" cmd /k npm run dev

echo Demarrage en cours, attends quelques secondes...
set /a essais=0
:attendre
curl -s -f -o nul --max-time 2 http://127.0.0.1:8000/api/health && curl -s -f -o nul --max-time 2 http://127.0.0.1:5173/ && goto pret
set /a essais+=1
if %essais% geq 90 (
  echo Un serveur ne repond pas. Regarde les messages dans les deux fenetres ouvertes.
  pause
  exit /b 1
)
ping -n 2 127.0.0.1 >nul
goto attendre

:pret
echo Le site est pret : http://127.0.0.1:5173
start "" "http://127.0.0.1:5173"
