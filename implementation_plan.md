# Implementation Plan - Smart File Organizer

## Overview

Ce document détaille le plan d'implémentation pour le Smart File Organizer (SFO), une application **TUI (Terminal User Interface)** Python utilisant **GLM 4.7** pour organiser intelligemment les fichiers.

> [!IMPORTANT]
> **Quota API à préserver** : Le système utilise un batching agressif pour limiter les appels API. Chaque batch de 50-100 fichiers = 1 appel API.

---

## Interface TUI avec Textual

### Pourquoi Textual ?

- **Moderne et visuel** : Widgets riches, couleurs, bordures, animations
- **Interactif** : Souris + clavier supportés
- **Temps réel** : Logs live, barres de progression
- **Cross-platform** : Windows, Linux, macOS
- **Terminal natif** : Pas besoin de navigateur ou de dépendances GUI lourdes

### Layout de l'application

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  🗂️ Smart File Organizer                                          [?] [X]  │
├─────────────────────────┬───────────────────────────────────────────────────┤
│  ⚙️ CONFIGURATION       │  📁 PREVIEW                                       │
│  ─────────────────────  │  ─────────────────────────────────────────────── │
│  📂 Target Path:        │  ├── 📂 Fine-Tuning/ (3 files)                   │
│  [C:\Users\...\Desktop] │  │   ├── lora_guide.pdf                          │
│                         │  │   ├── training_script.py                      │
│  🔍 Scan Depth: [1]     │  │   └── dataset_preparation.docx                │
│                         │  ├── 📂 Projects/ (5 files)                      │
│  📦 Batch Size: [50]    │  │   ├── 📂 Client-Alpha/                        │
│                         │  │   │   └── presentation.pptx                   │
│  🚫 Excluded:           │  │   └── meeting_notes.md                        │
│  [.lnk, .ini, .sys]     │  └── 📂 Misc/ (2 files)                          │
│                         │      └── random_note.txt                         │
│  [🔍 SCAN]              │                                                   │
│  [🤖 ANALYZE]           │  ───────────────────────────────────────────────  │
│  [✅ EXECUTE]           │  📊 Stats: 127 files | 6 folders | 2 API calls   │
│  [↩️ UNDO]              │                                                   │
├─────────────────────────┴───────────────────────────────────────────────────┤
│  📋 LOGS                                                         [CLEAR]   │
│  ─────────────────────────────────────────────────────────────────────────  │
│  [15:04:32] 🔍 Scanning C:\Users\Admin\Desktop...                          │
│  [15:04:33] ✓ Found 127 files (12 shortcuts excluded)                      │
│  [15:04:33] 📊 Analyzing batch 1/2 with GLM 4.7...                          │
│  [15:04:35] ✓ Batch 1 complete - 6 folders proposed                        │
│  [15:04:35] 📊 Analyzing batch 2/2 with GLM 4.7...                          │
│  ████████████████████░░░░░░░░░░░░░░░░░░░░░░░░░  45% Analyzing...            │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Widgets principaux

| Widget | Description |
|--------|-------------|
| **ConfigPanel** | Panneau latéral avec tous les paramètres modifiables |
| **PathInput** | Sélection du dossier cible avec autocomplétion |
| **FileTree** | Arborescence visuelle de l'organisation proposée |
| **LogView** | Logs temps réel avec horodatage et icônes |
| **ProgressBar** | Barre de progression pour scan/analyse/exécution |
| **StatsBar** | Statistiques en direct (fichiers, dossiers, API calls) |
| **ActionButtons** | Boutons Scan, Analyze, Execute, Undo |

---

## Proposed Changes

### Core Application

---

#### [NEW] [config.py](file:///C:/Users/Administrator/Downloads/Organizer/src/config.py)

Module de configuration centralisé.

**Responsabilités :**
- Charger les variables d'environnement (API key)
- Définir les constantes (extensions à ignorer, taille des batches)
- Gérer les chemins par défaut

**Éléments clés :**
```python
# Configuration
DEFAULT_TARGET = os.path.expanduser("~/Desktop")
IGNORED_EXTENSIONS = [".lnk", ".ini", ".sys"]
BATCH_SIZE = 50  # fichiers par appel API
MAX_DEPTH = 1    # profondeur des sous-dossiers à explorer
GLM_MODEL = "glm-4.7"  # Modèle GLM confirmé
```

---

#### [NEW] [scanner.py](file:///C:/Users/Administrator/Downloads/Organizer/src/scanner.py)

Module de scan des fichiers.

**Responsabilités :**
- Parcourir le dossier cible
- Collecter les métadonnées (nom, extension, taille, date)
- Filtrer les fichiers exclus (raccourcis, fichiers système)
- Explorer optionnellement les sous-dossiers (niveau 1)

**Interface principale :**
```python
@dataclass
class FileInfo:
    name: str
    path: Path
    extension: str
    size: int
    modified: datetime
    is_directory: bool

def scan_directory(path: Path, depth: int = 0) -> ScanResult:
    """Scanne un dossier et retourne la liste des fichiers."""
    ...
```

---

#### [NEW] [analyzer.py](file:///C:/Users/Administrator/Downloads/Organizer/src/analyzer.py)

Module d'interface avec l'API GLM.

**Responsabilités :**
- Construire les prompts optimisés
- Envoyer les requêtes en batch
- Parser les réponses JSON du LLM
- Gérer les erreurs API et retries

**Interface principale :**
```python
class FileAnalyzer:
    def __init__(self, api_key: str, model: str = "glm-4-0520"):
        self.client = ZhipuAI(api_key=api_key)
        self.model = model
    
    def analyze_files(self, files: list[FileInfo]) -> OrganizationPlan:
        """Analyse les fichiers et retourne un plan d'organisation."""
        batches = self._create_batches(files)
        results = []
        for batch in batches:
            result = self._analyze_batch(batch)
            results.append(result)
        return self._merge_results(results)
    
    def _create_prompt(self, files: list[FileInfo]) -> str:
        """Crée un prompt optimisé pour le batch de fichiers."""
        ...
```

**Stratégie de prompt :**
```
Tu es un assistant d'organisation de fichiers. Analyse cette liste de fichiers
et propose une structure de dossiers logique basée sur leur contenu sémantique.

Règles:
- Crée des noms de dossiers descriptifs (français ou anglais selon le contenu)
- Regroupe par thème/projet, PAS par extension
- Maximum 10-15 dossiers racine
- Profondeur max: 2 niveaux
- Retourne UNIQUEMENT du JSON valide

Fichiers:
{file_list}

Format de sortie:
{
  "folders": {
    "NomDossier": ["fichier1.ext", "fichier2.ext"],
    "AutreDossier/SousDossier": ["fichier3.ext"]
  },
  "conflicts": []
}
```

---

#### [NEW] [organizer.py](file:///C:/Users/Administrator/Downloads/Organizer/src/organizer.py)

Module d'exécution des opérations de fichiers.

**Responsabilités :**
- Créer les dossiers selon le plan
- Déplacer les fichiers
- Gérer les conflits (renommage)
- Logger toutes les opérations pour rollback
- Exécuter le rollback si demandé

**Interface principale :**
```python
@dataclass
class Operation:
    action: str  # "create_dir", "move", "rename"
    source: Path
    destination: Path
    timestamp: datetime

class FileOrganizer:
    def __init__(self, log_path: Path):
        self.log_path = log_path
        self.operations: list[Operation] = []
    
    def execute_plan(self, plan: OrganizationPlan, dry_run: bool = False) -> ExecutionResult:
        """Exécute le plan d'organisation."""
        ...
    
    def rollback(self) -> bool:
        """Annule la dernière organisation."""
        ...
    
    def _handle_conflict(self, source: Path, dest: Path) -> Path:
        """Gère les conflits de noms de fichiers."""
        # Ajoute _1, _2, etc. si le fichier existe
        ...
```

---

#### [NEW] [ui/](file:///C:/Users/Administrator/Downloads/Organizer/src/ui/) - Interface TUI

Module d'interface utilisateur avec Textual.

##### [NEW] [ui/app.py](file:///C:/Users/Administrator/Downloads/Organizer/src/ui/app.py)

Application principale Textual.

```python
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Header, Footer, Static, Button, Input, Tree, Log, ProgressBar

class SmartFileOrganizer(App):
    """Application TUI principale."""
    
    CSS_PATH = "styles.tcss"
    BINDINGS = [
        ("q", "quit", "Quitter"),
        ("s", "scan", "Scanner"),
        ("a", "analyze", "Analyser"),
        ("e", "execute", "Exécuter"),
        ("u", "undo", "Annuler"),
    ]
    
    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal():
            yield ConfigPanel(id="config")
            yield PreviewPanel(id="preview")
        yield LogPanel(id="logs")
        yield Footer()
```

##### [NEW] [ui/widgets.py](file:///C:/Users/Administrator/Downloads/Organizer/src/ui/widgets.py)

Widgets personnalisés.

```python
class ConfigPanel(Static):
    """Panneau de configuration avec paramètres modifiables."""
    
    def compose(self) -> ComposeResult:
        yield Static("⚙️ CONFIGURATION", classes="title")
        yield Static("📂 Target Path:")
        yield Input(placeholder="C:\\Users\\...\\Desktop", id="path_input")
        yield Static("🔍 Scan Depth:")
        yield Input(value="1", id="depth_input", type="integer")
        yield Static("📦 Batch Size:")
        yield Input(value="50", id="batch_input", type="integer")
        yield Button("🔍 Scan", id="btn_scan", variant="primary")
        yield Button("🤖 Analyze", id="btn_analyze")
        yield Button("✅ Execute", id="btn_execute", variant="success")
        yield Button("↩️ Undo", id="btn_undo", variant="warning")

class PreviewPanel(Static):
    """Panneau d'aperçu de l'organisation proposée."""
    
    def compose(self) -> ComposeResult:
        yield Static("📁 PREVIEW", classes="title")
        yield Tree("Files", id="file_tree")
        yield Static("", id="stats_bar")

class LogPanel(Static):
    """Panneau de logs temps réel."""
    
    def compose(self) -> ComposeResult:
        yield Static("📋 LOGS", classes="title")
        yield Log(id="log_view", max_lines=100)
        yield ProgressBar(id="progress", show_eta=True)
```

##### [NEW] [ui/styles.tcss](file:///C:/Users/Administrator/Downloads/Organizer/src/ui/styles.tcss)

Styles CSS pour Textual.

```css
Screen {
    background: $surface;
}

#config {
    width: 30%;
    background: $panel;
    border: solid $primary;
    padding: 1;
}

#preview {
    width: 70%;
    background: $panel;
    border: solid $secondary;
    padding: 1;
}

#logs {
    height: 12;
    background: $surface-darken-1;
    border: solid $accent;
    padding: 1;
}

.title {
    text-style: bold;
    color: $primary;
    margin-bottom: 1;
}

Button {
    margin: 1 0;
    width: 100%;
}
```

---

#### [NEW] [main.py](file:///C:/Users/Administrator/Downloads/Organizer/src/main.py)

Point d'entrée CLI de l'application.

**Responsabilités :**
- Parser les arguments CLI
- Orchestrer le flux complet
- Gérer les erreurs globales

**Interface CLI :**
```bash
Usage: python -m sfo [OPTIONS]

Options:
  --path PATH      Dossier cible (défaut: Bureau)
  --depth N        Profondeur d'exploration des sous-dossiers (défaut: 0)
  --undo           Annuler la dernière organisation
  --verbose        Mode debug
  --dry-run        Simuler sans exécuter
  --help           Afficher l'aide
```

---

### Configuration Files

---

#### [NEW] [requirements.txt](file:///C:/Users/Administrator/Downloads/Organizer/requirements.txt)

```
zhipuai>=2.0.0
python-dotenv>=1.0.0
textual>=0.47.0
rich>=13.0.0
typer>=0.9.0
```

---

#### [NEW] [.env.example](file:///C:/Users/Administrator/Downloads/Organizer/.env.example)

```
GLM_API_KEY=your_api_key_here
```

---

#### [NEW] [README.md](file:///C:/Users/Administrator/Downloads/Organizer/README.md)

Documentation utilisateur avec :
- Installation
- Configuration
- Exemples d'utilisation
- Troubleshooting

---

## Verification Plan

### Automated Tests

```bash
# Test unitaires
pytest tests/ -v

# Test du scanner avec un dossier de test
python -m pytest tests/test_scanner.py -v

# Test de l'analyzer avec mock API
python -m pytest tests/test_analyzer.py -v
```

### Manual Verification

1. **Test de scan :**
   ```bash
   python -m sfo --path "C:\Users\Administrator\Desktop" --dry-run --verbose
   ```
   - Vérifier que tous les fichiers sont listés
   - Vérifier que les `.lnk` sont exclus

2. **Test d'analyse :**
   - Exécuter sur un petit échantillon (< 20 fichiers)
   - Vérifier la structure JSON retournée
   - Vérifier la pertinence des catégories

3. **Test complet avec validation :**
   ```bash
   python -m sfo --path "C:\Users\Administrator\Desktop"
   ```
   - Vérifier le preview
   - Confirmer l'exécution
   - Vérifier les fichiers déplacés
   - Tester le rollback : `python -m sfo --undo`

---

## Order of Implementation

| Phase | Fichier | Durée estimée |
|-------|---------|---------------|
| 1 | `config.py` | 10 min |
| 2 | `scanner.py` | 30 min |
| 3 | `analyzer.py` | 45 min |
| 4 | `ui/styles.tcss` | 15 min |
| 5 | `ui/widgets.py` | 30 min |
| 6 | `ui/app.py` | 40 min |
| 7 | `organizer.py` | 40 min |
| 8 | `main.py` | 20 min |
| 9 | Tests & Documentation | 30 min |

**Total estimé : ~4 heures**

---

## Compte LLM à configurer

```python
# Configuration à mettre dans .env
GLM_API_KEY=<votre_clé_api_zhipu>

# Dans le code (analyzer.py)
from zhipuai import ZhipuAI

client = ZhipuAI(api_key=os.getenv("GLM_API_KEY"))

response = client.chat.completions.create(
    model="glm-4.7",  # Modèle GLM confirmé
    messages=[
        {"role": "system", "content": "Tu es un assistant d'organisation de fichiers."},
        {"role": "user", "content": prompt}
    ],
    temperature=0.3,  # Basse température pour des résultats cohérents
    top_p=0.7,
    max_tokens=4096
)
