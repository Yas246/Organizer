"""Configuration du Smart File Organizer."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Chemins par défaut
DEFAULT_TARGET = Path(os.path.expanduser("~/Desktop"))
PROJECT_ROOT = Path(__file__).parent.parent
LOGS_DIR = PROJECT_ROOT / "logs"

# Fichiers exclus (extensions)
IGNORED_EXTENSIONS = {".lnk", ".ini", ".sys", ".tmp", ".cache"}

# Configuration GLM API
GLM_API_KEY = os.getenv("GLM_API_KEY", "")
GLM_MODEL = "glm-4.7"  # Modèle GLM 4.7
GLM_TEMPERATURE = 0.3
GLM_TOP_P = 0.7
GLM_MAX_TOKENS = 64000  # Augmenté pour permettre des réponses plus longues (max 128K)

# Configuration du batching
BATCH_SIZE = 50  # fichiers par appel API
MAX_BATCHES = 10  # nombre maximum de batches (pour confirmation)

# Configuration du scan
MAX_DEPTH = 2  # profondeur maximale des sous-dossiers à explorer

# Fichiers de log
UNDO_LOG_FILE = LOGS_DIR / "undo_log.json"
CACHE_FILE = LOGS_DIR / "scan_cache.json"

# Créer le dossier logs s'il n'existe pas
LOGS_DIR.mkdir(exist_ok=True)


def get_api_key() -> str:
    """Retourne la clé API GLM."""
    if not GLM_API_KEY:
        raise ValueError(
            "GLM_API_KEY non trouvée. Veuillez créer un fichier .env avec GLM_API_KEY=votre_clé"
        )
    return GLM_API_KEY


def validate_config() -> bool:
    """Valide la configuration."""
    try:
        get_api_key()
        return True
    except ValueError:
        return False
