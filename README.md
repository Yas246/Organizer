# Smart File Organizer (SFO)

Application Python TUI (Terminal User Interface) qui utilise l'IA GLM 4.7 pour organiser intelligemment vos fichiers.

## Features

- **Scan intelligent** : Analyse les fichiers et leurs métadonnées
- **Analyse sémantique** : Utilise GLM 4.7 pour regrouper les fichiers par thème
- **Interface TUI moderne** : Interface visuelle dans le terminal avec Textual
- **Mode Preview** : Vérifiez l'organisation avant d'exécuter
- **Rollback** : Annulez facilement les modifications
- **Batching optimisé** : Minimise les appels API (50-100 fichiers par appel)

## Installation

### Prérequis

- Python 3.10+
- Une clé API GLM (ZhipuAI)

### Setup

1. Cloner le projet :
```bash
cd Organizer
```

2. Installer les dépendances :
```bash
pip install -r requirements.txt
```

3. Configurer la clé API :
```bash
cp .env.example .env
```

Éditez le fichier `.env` et ajoutez votre clé :
```
GLM_API_KEY=votre_clé_ici
```

## Utilisation

### Mode TUI (Interface graphique)

Lancez l'application avec l'interface TUI :

```bash
python -m src.main
```

Ou spécifiez un dossier cible :

```bash
python -m src.main --path "C:\Users\YourName\Desktop"
```

**Raccourcis clavier dans la TUI :**
- `q` : Quitter
- `s` : Scanner
- `a` : Analyser
- `e` : Exécuter
- `u` : Annuler (undo)

### Mode CLI (Ligne de commande)

Pour un scan simple sans interface :

```bash
# Scanner et afficher les résultats
python -m src.main --no-tui --path "C:\Users\YourName\Documents"

# Annuler la dernière organisation
python -m src.main --undo

# Mode verbose pour le debug
python -m src.main --verbose
```

## Options

| Option | Description | Défaut |
|--------|-------------|--------|
| `--path`, `-p` | Dossier cible | Bureau Windows |
| `--depth`, `-d` | Profondeur des sous-dossiers | 0 |
| `--undo`, `-u` | Annuler la dernière organisation | - |
| `--verbose`, `-v` | Mode debug | False |
| `--no-tui` | Désactiver l'interface TUI | False |

## Structure du projet

```
smart-file-organizer/
├── src/
│   ├── __init__.py
│   ├── main.py              # Point d'entrée CLI
│   ├── config.py            # Configuration
│   ├── scanner.py           # Scan des fichiers
│   ├── analyzer.py          # Interface GLM API
│   ├── organizer.py         # Exécution & rollback
│   └── ui/
│       ├── __init__.py
│       ├── app.py           # Application TUI
│       ├── widgets.py       # Widgets personnalisés
│       └── styles.tcss      # Styles CSS
├── logs/
│   └── undo_log.json        # Historique pour rollback
├── .env                     # Clé API (à créer)
├── requirements.txt
└── README.md
```

## Fonctionnement

1. **Scan** : Analyse le dossier cible et collecte les métadonnées
2. **Analyse** : Envoie les fichiers par batch à GLM 4.7
3. **Proposition** : Affiche la structure de dossiers suggérée
4. **Exécution** : Déplace les fichiers après validation
5. **Rollback** : Permet d'annuler si nécessaire

## Fichiers exclus

Par défaut, les fichiers avec ces extensions sont ignorés :
- `.lnk` (Raccourcis Windows)
- `.ini` (Fichiers de configuration)
- `.sys` (Fichiers système)
- `.tmp` (Fichiers temporaires)
- `.cache` (Cache)

## Sécurité

- **Mode dry-run** : Toujours un preview avant exécution
- **Rollback** : Historique complet pour annulation
- **Conflits** : Gestion automatique avec renommage
- **API Key** : Stockée dans `.env`, jamais en clair dans le code

## Troubleshooting

### Erreur "GLM_API_KEY non trouvée"

Vérifiez que vous avez créé un fichier `.env` avec votre clé API.

### Erreur "Trop de fichiers"

Le système limite à 10 batches par analyse. Augmentez le `Batch Size` dans la TUI ou réduisez le nombre de fichiers.

### Problèmes de permissions

Certains dossiers système nécessitent des droits administrateur. Lancez le terminal en tant qu'administrateur si nécessaire.

## Licence

MIT

## Auteur

Créé avec Claude Code
