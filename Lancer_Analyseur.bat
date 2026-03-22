@echo off
title ANALYSEUR XML - MAIRIE DE CHATEAUBRIANT
:debut
cls
chcp 65001 >nul
echo ============================================================
echo         ANALYSEUR DE FICHIER XML - GENERATEUR
echo ============================================================
echo.
set /p target_id="   ENTREZ L'IDENTIFIANT DE L'EVENEMENT : "

echo.
echo    🚀 Analyse du XML et génération en cours pour l'ID %target_id%...
echo.

python -c "import generateur; generateur.lancer_generation_par_id('%target_id%')"

echo.
echo ✅ TERMINÉ ! Ouverture du dossier de résultats...
echo ============================================================

start "" "resultats_affiches"

pause
goto debut