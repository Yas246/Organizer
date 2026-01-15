"""Module d'analyse avec l'API GLM."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from openai import OpenAI

from src.config import (
    GLM_MAX_TOKENS,
    GLM_MODEL,
    GLM_TEMPERATURE,
    GLM_TOP_P,
    get_api_key,
    LOGS_DIR,
)
from src.scanner import FileInfo

# Configuration du logging (uniquement fichier, pas de console)
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / "analyzer.log"),
    ],
    force=True  # Force la reconfiguration pour éviter les doublons
)
logger = logging.getLogger(__name__)


@dataclass
class FolderProposal:
    """Proposition de dossier pour l'organisation."""

    name: str
    files: list[str]  # noms de fichiers


@dataclass
class OrganizationPlan:
    """Plan d'organisation proposé par le LLM."""

    folders: dict[str, list[str]]  # nom_dossier -> liste de fichiers
    conflicts: list[str]
    api_calls_used: int


class FileAnalyzer:
    """Analyseur de fichiers utilisant l'API GLM."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialise l'analyseur.

        Args:
            api_key: Clé API GLM (si None, utilise la config)
        """
        self.api_key = api_key or get_api_key()
        self.client = OpenAI(
            api_key=self.api_key,
            base_url="https://api.z.ai/api/coding/paas/v4"
        )
        self.model = GLM_MODEL

    def analyze_files(
        self, files: list[FileInfo], batch_size: int = 50
    ) -> OrganizationPlan:
        """
        Analyse les fichiers et retourne un plan d'organisation.

        Args:
            files: Liste des fichiers à analyser
            batch_size: Nombre de fichiers par batch

        Returns:
            OrganizationPlan: Plan d'organisation proposé
        """
        logger.info(f"Starting analysis of {len(files)} files")

        if not files:
            logger.warning("No files to analyze")
            return OrganizationPlan(
                folders={}, conflicts=[], api_calls_used=0
            )

        # Créer les batches
        batches = self._create_batches(files, batch_size)
        logger.info(f"Created {len(batches)} batches")

        if len(batches) > 10:
            error_msg = (
                f"Trop de fichiers ({len(files)}): nécessiterait {len(batches)} appels API. "
                "Veuillez réduire la taille ou augmenter le batch size."
            )
            logger.error(error_msg)
            raise ValueError(error_msg)

        # Analyser chaque batch AVEC contexte accumulé
        all_folders = {}
        all_conflicts = []
        existing_folders_context = {}  # Contexte des dossiers déjà créés

        for i, batch in enumerate(batches, 1):
            logger.info(f"Analyzing batch {i}/{len(batches)} with {len(batch)} files")
            # Log tous les fichiers du batch pour debug
            for f in batch:
                logger.debug(f"  - {f.name} ({f.extension})")

            # Envoyer le contexte des dossiers existants
            result = self._analyze_batch(batch, existing_folders_context)
            logger.info(f"Batch {i} result: {len(result.get('folders', {}))} folders")

            # Fusionner intelligemment les résultats
            all_folders = self._merge_folders(all_folders, result["folders"])
            all_conflicts.extend(result.get("conflicts", []))

            # Mettre à jour le contexte pour les prochains batches
            existing_folders_context = all_folders.copy()

        # Fusion finale pour dédoublonner les dossiers similaires
        all_folders = self._finalize_folders(all_folders)

        logger.info(f"Analysis complete: {len(all_folders)} folders proposed (after merging)")

        return OrganizationPlan(
            folders=all_folders,
            conflicts=all_conflicts,
            api_calls_used=len(batches),
        )

    def _create_batches(
        self, files: list[FileInfo], batch_size: int
    ) -> list[list[FileInfo]]:
        """Crée des batches de fichiers."""
        batches = []
        for i in range(0, len(files), batch_size):
            batches.append(files[i : i + batch_size])
        return batches

    def _analyze_batch(self, files: list[FileInfo], existing_folders: dict = None) -> dict:
        """
        Analyse un batch de fichiers.

        Args:
            files: Liste des fichiers du batch
            existing_folders: Dossiers déjà créés par les batches précédents

        Returns:
            dict: Résultat JSON de l'analyse
        """
        if existing_folders is None:
            existing_folders = {}

        prompt = self._create_prompt(files, existing_folders)
        logger.debug(f"Sending prompt to API ({len(prompt)} chars)")

        try:
            logger.info(f"Calling API with model {self.model}")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Tu es un assistant d'organisation de fichiers. "
                        "Tu réponds uniquement en JSON valide.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=GLM_TEMPERATURE,
                top_p=GLM_TOP_P,
                max_tokens=GLM_MAX_TOKENS,
            )

            # Extraire et parser la réponse
            content = response.choices[0].message.content.strip()
            logger.debug(f"API response received ({len(content)} chars)")

            # Nettoyer le contenu (enlever les balises de code markdown si présentes)
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()

            result = json.loads(content)
            logger.info(f"Successfully parsed JSON response")
            # Vérifier si tous les fichiers sont dans la réponse
            files_in_response = sum(len(files) for files in result.get("folders", {}).values())
            logger.info(f"Files in response: {files_in_response}/{len(files)}")
            if files_in_response < len(files):
                logger.warning(f"Missing {len(files) - files_in_response} files in response!")
            return result

        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {e}")
            logger.error(f"Raw content: {content[:500]}...")
            return {"folders": {}, "conflicts": ["JSON parsing error"]}
        except Exception as e:
            logger.error(f"API error: {type(e).__name__}: {e}")
            return {"folders": {}, "conflicts": [str(e)]}

    def _create_prompt(self, files: list[FileInfo], existing_folders: dict = None) -> str:
        """
        Crée un prompt optimisé pour le batch de fichiers.

        Args:
            files: Liste des fichiers à analyser
            existing_folders: Dossiers déjà créés par les batches précédents

        Returns:
            str: Prompt pour l'API
        """
        if existing_folders is None:
            existing_folders = {}

        # Préparer la liste des fichiers
        file_list = []
        for f in files:
            # Nom avec extension
            file_list.append(f.name)

        files_text = "\n".join(f"  - {f}" for f in file_list)

        # Construire le contexte des dossiers existants
        context_text = ""
        if existing_folders:
            context_text = "\nDossiers existants déjà créés (ESSAYE DE RÉUTILISER CES DOSSIERS SI POSSIBLE):\n"
            for folder_name, folder_files in existing_folders.items():
                # Afficher un aperçu du contenu (max 5 fichiers)
                preview = folder_files[:5]
                if len(folder_files) > 5:
                    preview.append(f"... et {len(folder_files) - 5} autres")
                context_text += f"  - {folder_name}/ (contient: {', '.join(preview)})\n"

        prompt = f"""Tu es un assistant d'organisation de fichiers. Analyse cette liste de fichiers et propose une structure de dossiers logique basée sur leur contenu sémantique.

Règles importantes:
- Crée des noms de dossiers descriptifs (en français OU en anglais selon le contenu des fichiers)
- Regroupe par THÈME/PROJET, PAS par extension de fichier
- Maximum 10-15 dossiers racine
- Profondeur maximale: 2 niveaux (ex: "Projets/Client-Alpha")
- Mets les fichiers généraux ou difficiles à classer dans un dossier "Misc" ou "Divers"
- Retourne UNIQUEMENT du JSON valide, sans aucun texte avant ou après
{context_text if context_text else ""}

Fichiers à organiser:
{files_text}

Format de sortie attendu (JSON uniquement):
{{
  "folders": {{
    "NomDuDossier": ["fichier1.ext", "fichier2.ext"],
    "Projets/Sous-Dossier": ["fichier3.ext"]
  }},
  "conflicts": []
}}"""

        return prompt

    def _merge_folders(self, existing: dict, new: dict) -> dict:
        """
        Fusionne intelligemment deux structures de dossiers.

        Args:
            existing: Dossiers existants
            new: Nouveaux dossiers à fusionner

        Returns:
            dict: Structure fusionnée
        """
        merged = existing.copy()

        for folder_name, files in new.items():
            if folder_name in merged:
                # Le dossier existe déjà, fusionner les fichiers
                merged[folder_name].extend(files)
                # Supprimer les doublons
                merged[folder_name] = list(set(merged[folder_name]))
            else:
                # Nouveau dossier, vérifier si un dossier similaire existe
                similar = self._find_similar_folder(folder_name, merged.keys())
                if similar:
                    # Fusionner avec le dossier similaire
                    logger.info(f"Merging similar folders: '{folder_name}' -> '{similar}'")
                    merged[similar].extend(files)
                    merged[similar] = list(set(merged[similar]))
                else:
                    # Ajouter comme nouveau dossier
                    merged[folder_name] = files

        return merged

    def _find_similar_folder(self, folder_name: str, existing_names: list[str]) -> str | None:
        """
        Trouve un dossier avec un nom similaire.

        Args:
            folder_name: Nom du dossier à rechercher
            existing_names: Liste des noms existants

        Returns:
            str | None: Nom du dossier similaire ou None
        """
        # Normaliser le nom pour la comparaison
        def normalize(name: str) -> str:
            return name.lower().replace("_", " ").replace("-", " ").strip()

        target = normalize(folder_name)

        for existing in existing_names:
            existing_norm = normalize(existing)

            # Vérifier l'égalité exacte (après normalisation)
            if target == existing_norm:
                return existing

            # Vérifier si un nom est contenu dans l'autre
            if target in existing_norm or existing_norm in target:
                return existing

            # Vérifier les variations courantes
            variations = {
                "documents": ["docs", "doc"],
                "images": ["pictures", "pics", "img", "photos"],
                "videos": ["video", "movies"],
                "projects": ["projets", "proj"],
                "code": ["source", "src", "dev", "development"],
                "misc": ["divers", "diverse", "other", "autres"],
            }

            for main_name, variants in variations.items():
                if target in [main_name] + variants and existing_norm in [main_name] + variants:
                    return existing

        return None

    def _finalize_folders(self, folders: dict) -> dict:
        """
        Fusion finale pour dédoublonner et nettoyer les dossiers.

        Args:
            folders: Structure de dossiers

        Returns:
            dict: Structure finale nettoyée
        """
        # Pass de fusion supplémentaire pour attraper les doublons restants
        merged = {}
        processed = set()

        for folder_name in sorted(folders.keys()):
            if folder_name in processed:
                continue

            similar = self._find_similar_folder(folder_name, [k for k in folders.keys() if k not in processed])

            if similar and similar != folder_name:
                # Fusionner
                logger.info(f"Final merge: '{folder_name}' + '{similar}'")
                target_name = similar if similar in merged else folder_name
                other_name = folder_name if similar in merged else similar

                if target_name not in merged:
                    merged[target_name] = []
                merged[target_name].extend(folders[target_name])
                merged[target_name].extend(folders[other_name])
                merged[target_name] = list(set(merged[target_name]))
                processed.add(other_name)
            else:
                # Garder tel quel
                merged[folder_name] = folders[folder_name]

            processed.add(folder_name)

        return merged
