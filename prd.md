# PRD - Smart File Organizer (SFO)

## 1. Vue d'ensemble

**Nom du projet :** Smart File Organizer (SFO)  
**Type :** Application CLI Python  
**Objectif :** Organiser automatiquement les fichiers d'un dossier (typiquement le Bureau Windows) de manière intelligente en utilisant le LLM GLM 4.7 pour créer une structure de dossiers sémantiquement cohérente.

---

## 2. Problème à résoudre

L'utilisateur accumule de nombreux fichiers sur son Bureau Windows sans organisation. Le tri manuel est chronophage et fastidieux. Il faut un système intelligent capable de :

- Analyser les fichiers présents
- Comprendre leur contenu/contexte via leurs noms et métadonnées
- Proposer une organisation logique et sémantique
- Exécuter le tri après validation de l'utilisateur

---

## 3. Contraintes techniques

| Contrainte          | Détail                                   |
| ------------------- | ---------------------------------------- |
| **Quota API**       | 120 prompts / 5 heures (GLM Coding Plan) |
| **Modèle**          | GLM 4.7 (pas de vision nécessaire)       |
| **SDK**             | `zhipuai` Python SDK                     |
| **Plateforme**      | Windows (PowerShell / CMD)               |
| **Fichiers exclus** | Raccourcis Windows (`.lnk`)              |

---

## 4. Fonctionnalités clés

### 4.1 Scan intelligent

- Scanner le dossier cible (défaut : Bureau)
- Récupérer : nom, extension, taille, date de modification
- Optionnel : explorer les sous-dossiers existants (niveau 1 seulement) pour identifier des regroupements potentiels
- Exclure automatiquement les fichiers `.lnk`

### 4.2 Analyse sémantique par batch

Pour économiser les tokens API :

- **Regrouper les fichiers** en batches de ~50-100 fichiers par appel API
- Envoyer un seul prompt contenant la liste des fichiers
- Le LLM retourne un JSON structuré avec les propositions de dossiers

### 4.3 Mode Preview

- Afficher clairement la structure proposée AVANT exécution
- Format arborescent dans le terminal
- Montrer :
  - Nouveaux dossiers à créer
  - Fichiers à déplacer et leur destination
  - Fichiers ignorés (raccourcis, etc.)

### 4.4 Exécution après confirmation

- L'utilisateur valide ou modifie la proposition
- Exécution atomique avec gestion des erreurs
- Gestion des conflits de noms (renommage automatique avec suffixe)
- Journalisation des actions pour rollback potentiel

### 4.5 Rollback

- Garder un fichier `undo_log.json` pour pouvoir annuler les modifications
- Commande `--undo` pour revenir à l'état précédent

---

## 5. Architecture technique

```
smart-file-organizer/
├── src/
│   ├── __init__.py
│   ├── main.py              # Point d'entrée CLI
│   ├── scanner.py           # Scan des fichiers
│   ├── analyzer.py          # Interface avec GLM API
│   ├── organizer.py         # Logique de déplacement
│   ├── preview.py           # Affichage du preview
│   └── config.py            # Configuration
├── logs/
│   └── undo_log.json        # Historique pour rollback
├── .env                     # Clé API GLM
├── requirements.txt
└── README.md
```

---

## 6. Interface utilisateur (CLI)

```bash
# Scan et organisation du Bureau (par défaut)
python -m sfo

# Spécifier un dossier
python -m sfo --path "C:\Users\User\Documents\Mess"

# Inclure les sous-dossiers niveau 1
python -m sfo --depth 1

# Annuler la dernière organisation
python -m sfo --undo

# Mode verbose (debug)
python -m sfo --verbose
```

### Flux utilisateur typique :

```
$ python -m sfo

🔍 Scanning: C:\Users\Administrator\Desktop
   Found 127 files (excluding 12 shortcuts)
   Found 8 existing folders

📊 Analyzing with GLM 4.7 (batch 1/2)...
   ✓ Batch processed (used 1 API call)
📊 Analyzing with GLM 4.7 (batch 2/2)...
   ✓ Batch processed (used 1 API call)

📁 Proposed organization:
├── 📂 Fine-Tuning/
│   ├── lora_guide.pdf
│   ├── training_script.py
│   └── dataset_preparation.docx
├── 📂 Projects/
│   ├── project_alpha/
│   └── client_presentation.pptx
├── 📂 Images/
│   ├── Screenshots/
│   │   ├── screenshot_2024_01.png
│   │   └── error_log_capture.png
│   └── Misc/
│       └── vacation_photo.jpg
├── 📂 Archives/
│   └── backup_2023.zip
└── 📂 Misc/
    └── random_note.txt

⚙️ Summary:
   - 6 new folders to create
   - 127 files to organize
   - Estimated API usage: 2/1100 calls

? Proceed with organization? [Y]es / [N]o / [E]dit:
```

---

## 7. Stratégie d'optimisation des tokens

### 7.1 Prompt Engineering efficace

Le prompt sera structuré pour minimiser l'usage de tokens tout en maximisant la qualité :

```
You are a file organization assistant. Given the file list below,
group them into logical folders based on semantic similarity.

Rules:
- Create meaningful folder names (French or English based on content)
- Group by topic/project, NOT by extension
- Max 10-15 root folders
- Subfolder depth: max 2 levels
- Return ONLY valid JSON

Files:
[list of filenames with extensions]

Output format:
{"folders": {"FolderName": ["file1.ext", "file2.ext"]}}
```

### 7.2 Batching intelligent

| Nombre de fichiers | Appels API estimés    |
| ------------------ | --------------------- |
| < 100              | 1                     |
| 100-200            | 2                     |
| 200-500            | 3-5                   |
| > 500              | Demander confirmation |

### 7.3 Cache local

- Sauvegarder les résultats d'analyse localement
- Réutiliser si le même dossier est re-scanné sans changements

---

## 8. Gestion des conflits

| Scénario                   | Action                                 |
| -------------------------- | -------------------------------------- |
| Fichier du même nom existe | Renommer avec suffixe `_1`, `_2`, etc. |
| Dossier cible existe déjà  | Fusionner (ajouter les fichiers)       |
| Fichier verrouillé         | Skip + log warning                     |
| Permission refusée         | Skip + log error                       |

---

## 9. Sécurité et fiabilité

- **Mode dry-run** : Preview obligatoire avant exécution
- **Rollback** : Historique complet des opérations
- **Exclude patterns** : Possibilité d'exclure des patterns (via config)
- **API key** : Stockée dans `.env`, jamais en clair dans le code

---

## 10. Métriques de succès

| Métrique                 | Objectif                                         |
| ------------------------ | ------------------------------------------------ |
| Taux d'organisation      | > 95% des fichiers classés                       |
| Usage API                | < 5 appels pour un bureau moyen (< 200 fichiers) |
| Temps d'exécution        | < 30 secondes pour scan + analyse                |
| Satisfaction utilisateur | Preview clair et organisation pertinente         |

---

## 11. Évolutions futures (hors scope v1)

- Interface web locale (Flask/FastAPI)
- Planification automatique (tâche cron/scheduled task)
- Apprentissage des préférences utilisateur
- Support multi-dossiers simultanés
- Intégration avec cloud storage (OneDrive, Google Drive)
