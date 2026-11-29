PROJET RCR - Mini-projet : Logique des défauts
USTHB - 4-ING-IA 
Auteur(s) : Chebira Dhikra

DESCRIPTION
Application graphique pour la logique des défauts de Reiter : saisie de W et
D, calcul de toutes les extensions, conséquences sceptiques et crédules,
sauvegarde/chargement, trace de construction des extensions.

PRÉREQUIS
- Python 3.10 ou plus (testé avec Python 3.14).
- Aucune bibliothèque externe : uniquement la bibliothèque standard
  (tkinter, json, re, itertools). Pas d'environnement virtuel nécessaire.
- Linux uniquement : si tkinter manque, installer  sudo apt install python3-tk

LANCEMENT
Depuis le dossier du projet :
    python main.py

TESTS AUTOMATIQUES
    python -m unittest discover -s tests -t . -v

SYNTAXE
- Connecteurs : ~ (non)  & (et)  | (ou)  -> (implique)  <-> (équivalence)
  (les symboles ¬ ∧ ∨ → ⊃ ↔ sont aussi acceptés)
- Atomes : p, Bird, Bird(tweety), R(a,b)
- Variables : x, y, z (défauts/formules « ouverts », instanciés sur toutes
  les constantes de la théorie). Tout autre argument est une constante.
- Défaut : prérequis : just1, just2 / conséquent  (prérequis vide autorisé)

FICHIERS
- Enregistrer / Ouvrir : fichier .json (W, D et extensions).
- Importer .txt : un élément par ligne ; une ligne contenant « : » est un
  défaut, sinon une formule de W ; les lignes commençant par # sont ignorées.
- Menu Exemples : théories du cours (dossier examples/).

STRUCTURE
core/    logique (formula, reasoner, theory, grounding, extensions, storage)
gui/     interface Tkinter (aucun calcul logique)
examples/ théories d'exemple      tests/ tests unitaires

FONCTIONNALITÉS SUPPLÉMENTAIRES (étape 6)
- Onglet « Trace de construction » : pour chaque extension, défaut appliqué
  à chaque étape, défauts bloqués et raison, vérification finale.
- Onglet « Requête » : pour Sceptique ? / Crédule ?, liste des extensions
  qui contiennent φ ou non, et niveau de φ (hiérarchie de la diapo 22).
- Menu Exemples.