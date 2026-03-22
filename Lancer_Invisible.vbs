Set WshShell = CreateObject("WScript.Shell")
' Cette ligne lance le script sans ouvrir de fenêtre noire (le 0 à la fin veut dire "caché")
WshShell.Run "python generateur.py", 0, False