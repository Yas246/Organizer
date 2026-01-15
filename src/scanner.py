"""Module de scan des fichiers."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.config import IGNORED_EXTENSIONS, MAX_DEPTH


@dataclass
class FileInfo:
    """Informations sur un fichier."""

    name: str
    path: Path
    extension: str
    size: int
    modified: datetime
    is_directory: bool = False
    relative_path: str = ""  # Chemin relatif au dossier scanné

    def __str__(self) -> str:
        """Représentation textuelle du fichier."""
        rel_path = f" ({self.relative_path})" if self.relative_path else ""
        return f"{self.name} ({self.extension if self.extension else 'dir'}){rel_path}"


@dataclass
class ScanResult:
    """Résultat d'un scan."""

    files: list[FileInfo]
    total_size: int
    scanned_path: Path
    ignored_count: int
    directory_count: int


def scan_directory(
    path: Path, depth: int = 0, max_depth: int = MAX_DEPTH, parent_rel_path: str = ""
) -> ScanResult:
    """
    Scanne un dossier et retourne la liste des fichiers.

    Args:
        path: Chemin du dossier à scanner
        depth: Profondeur actuelle (pour appel récursif)
        max_depth: Profondeur maximale d'exploration
        parent_rel_path: Chemin relatif parent (pour appel récursif)

    Returns:
        ScanResult: Résultat du scan
    """
    if not path.exists():
        raise FileNotFoundError(f"Le dossier {path} n'existe pas")

    if not path.is_dir():
        raise NotADirectoryError(f"{path} n'est pas un dossier")

    files: list[FileInfo] = []
    ignored_count = 0
    directory_count = 0
    total_size = 0

    try:
        for item in path.iterdir():
            # Ignorer les fichiers cachés (commençant par .)
            if item.name.startswith("."):
                ignored_count += 1
                continue

            # Calculer le chemin relatif
            rel_path = f"{parent_rel_path}/{item.name}" if parent_rel_path else item.name

            if item.is_dir():
                directory_count += 1

                # Explorer les sous-dossiers si depth < max_depth
                if depth < max_depth:
                    sub_result = scan_directory(item, depth + 1, max_depth, rel_path)
                    files.extend(sub_result.files)
                    total_size += sub_result.total_size
                    ignored_count += sub_result.ignored_count
                    directory_count += sub_result.directory_count

            elif item.is_file():
                # Vérifier l'extension
                extension = item.suffix.lower()
                if extension in IGNORED_EXTENSIONS:
                    ignored_count += 1
                    continue

                # Récupérer les métadonnées
                stat = item.stat()
                file_info = FileInfo(
                    name=item.name,
                    path=item,
                    extension=extension,
                    size=stat.st_size,
                    modified=datetime.fromtimestamp(stat.st_mtime),
                    relative_path=parent_rel_path,  # Stocker le chemin du dossier parent
                )
                files.append(file_info)
                total_size += stat.st_size

    except PermissionError:
        # Ignorer les dossiers sans permission
        pass

    return ScanResult(
        files=files,
        total_size=total_size,
        scanned_path=path,
        ignored_count=ignored_count,
        directory_count=directory_count,
    )


def format_size(size_bytes: int) -> str:
    """Formate une taille en octets en format lisible."""
    for unit in ["o", "Ko", "Mo", "Go", "To"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} Po"
