"""Module d'exécution des opérations de fichiers."""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from shutil import move
from typing import Optional

from src.analyzer import OrganizationPlan
from src.config import UNDO_LOG_FILE
from src.scanner import FileInfo


@dataclass
class Operation:
    """Opération effectuée sur un fichier."""

    action: str  # "create_dir", "move", "rename"
    source: Path
    destination: Path
    timestamp: datetime


@dataclass
class ExecutionResult:
    """Résultat d'une exécution."""

    success: bool
    operations_count: int
    errors: list[str]


class FileOrganizer:
    """Organisateur de fichiers."""

    def __init__(self, log_path: Path = UNDO_LOG_FILE):
        """
        Initialise l'organisateur.

        Args:
            log_path: Chemin du fichier de log pour rollback
        """
        self.log_path = log_path
        self.operations: list[Operation] = []

    def execute_plan(
        self,
        plan: OrganizationPlan,
        files: list[FileInfo],
        target_path: Path,
        dry_run: bool = False,
    ) -> ExecutionResult:
        """
        Exécute le plan d'organisation.

        Args:
            plan: Plan d'organisation
            files: Liste des fichiers scannés
            target_path: Dossier cible
            dry_run: Si True, simule sans exécuter

        Returns:
            ExecutionResult: Résultat de l'exécution
        """
        self.operations.clear()
        errors = []
        operations_count = 0

        try:
            # Créer un mapping nom de fichier -> FileInfo (gère les doublons)
            file_map = {}
            for f in files:
                if f.name not in file_map:
                    file_map[f.name] = []
                file_map[f.name].append(f)

            # Créer les dossiers et déplacer les fichiers
            for folder_name, file_names in plan.folders.items():
                # Créer le dossier
                folder_path = target_path / folder_name

                if not dry_run:
                    folder_path.mkdir(parents=True, exist_ok=True)

                self.operations.append(
                    Operation(
                        action="create_dir",
                        source=Path(""),
                        destination=folder_path,
                        timestamp=datetime.now(),
                    )
                )
                operations_count += 1

                # Déplacer les fichiers
                for file_name in file_names:
                    if file_name not in file_map or not file_map[file_name]:
                        errors.append(f"File not found: {file_name}")
                        continue

                    # Prendre le premier fichier dispo et le retirer de la liste
                    file_info_list = file_map[file_name]
                    file_info = file_info_list.pop(0)
                    dest_path = folder_path / file_name

                    # Gérer les conflits
                    dest_path = self._handle_conflict(
                        file_info.path, dest_path, dry_run
                    )

                    if not dry_run:
                        try:
                            move(str(file_info.path), str(dest_path))
                        except Exception as e:
                            errors.append(f"Error moving {file_name}: {e}")
                            continue

                    self.operations.append(
                        Operation(
                            action="move",
                            source=file_info.path,
                            destination=dest_path,
                            timestamp=datetime.now(),
                        )
                    )
                    operations_count += 1

            # Sauvegarder le log
            if not dry_run:
                self._save_log()

            return ExecutionResult(
                success=len(errors) == 0,
                operations_count=operations_count,
                errors=errors,
            )

        except Exception as e:
            errors.append(f"Fatal error: {e}")
            return ExecutionResult(
                success=False, operations_count=operations_count, errors=errors
            )

    def _handle_conflict(
        self, source: Path, dest: Path, dry_run: bool
    ) -> Path:
        """
        Gère les conflits de noms de fichiers.

        Args:
            source: Chemin source
            dest: Chemin de destination
            dry_run: Mode simulation

        Returns:
            Path: Chemin de destination (éventuellement modifié)
        """
        if not dest.exists():
            return dest

        # Ajouter un suffixe
        counter = 1
        stem = dest.stem
        suffix = dest.suffix
        parent = dest.parent

        while True:
            new_name = f"{stem}_{counter}{suffix}"
            new_path = parent / new_name
            if not new_path.exists():
                return new_path
            counter += 1

    def _save_log(self) -> None:
        """Sauvegarde le log des opérations pour rollback."""
        log_data = []
        for op in self.operations:
            log_data.append(
                {
                    "action": op.action,
                    "source": str(op.source),
                    "destination": str(op.destination),
                    "timestamp": op.timestamp.isoformat(),
                }
            )

        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.log_path, "w", encoding="utf-8") as f:
            json.dump(log_data, f, indent=2, ensure_ascii=False)

    def rollback(self) -> bool:
        """
        Annule la dernière organisation.

        Returns:
            bool: True si succès, False sinon
        """
        if not self.log_path.exists():
            return False

        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                log_data = json.load(f)

            # Inverser les opérations (de la dernière à la première)
            for op_data in reversed(log_data):
                action = op_data["action"]
                source = Path(op_data["source"])
                destination = Path(op_data["destination"])

                if action == "move":
                    # Restaurer le fichier à sa place originale
                    if destination.exists():
                        move(str(destination), str(source))

                elif action == "create_dir":
                    # Supprimer le dossier s'il est vide
                    if destination.exists() and destination.is_dir():
                        try:
                            destination.rmdir()
                        except:
                            pass  # Pas grave si le dossier n'est pas vide

            # Supprimer le log
            self.log_path.unlink()
            return True

        except Exception:
            return False
