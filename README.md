# Ma Bibliothèque

Application légère (un seul fichier) pour gérer votre bibliothèque personnelle.

## Installation

```bash
pip install -r requirements.txt
```

## Lancement

```bash
streamlit run app.py
```

L'application s'ouvre dans votre navigateur (http://localhost:8501).

## Raccourci avec icône (Windows)

Après avoir téléchargé `icone.ico` et `Creer_raccourci.bat` à côté de
`app.py`, double-cliquez sur **Creer_raccourci.bat** : un raccourci
« Ma Bibliotheque » avec l'icône livre ouvert est créé sur le bureau.
Il suffit ensuite de double-cliquer sur ce raccourci pour lancer
l'application.

## Fonctionnement

- **📚 Bibliothèque** : tous vos livres lus, classés par genre. Recherche,
  filtre par genre, modification (✏️) et suppression (🗑️).
- **📖 À lire** : les livres achetés à lire. Cochez **Lu** quand le livre est
  terminé : il passe automatiquement dans la bibliothèque.
- **💡 Idées de lecture** : les livres que vous aimeriez acheter. Le bouton 📖
  déplace une idée vers « À lire ».
- **🤝 Prêts** : enregistrez un livre prêté, à qui et quand ; bouton 🔙 au
  retour. Les livres prêtés sont marqués 🔴 dans la bibliothèque.
- **💾 Sauvegarde** : téléchargement de la sauvegarde complète (JSON) ou de la
  seule bibliothèque, restauration depuis un fichier. Chaque modification crée
  aussi une sauvegarde horodatée dans le dossier `sauvegardes/` (30 gardées).
- **🖨️ Export imprimable** : liste de toute la bibliothèque ou d'auteurs /
  genres choisis, en PDF ou en HTML imprimable.

## Données

Les fichiers `bibliotheque.json`, `a_lire.json`, `idees_lecture.json` et
`prets.json` sont placés à côté de `app.py`. Vos fichiers existants sont
reconnus tels quels (les anciens champs `À_lire` et `lu` sont convertis
automatiquement). Le dossier `D:/Bibliotheque` n'est plus utilisé : copiez
simplement vos JSON à côté de l'application.
