"""Point d'entrée CLI de Smart File Organizer."""

import sys
from pathlib import Path

import typer
from rich.console import Console

from src.config import DEFAULT_TARGET, validate_config
from src.organizer import FileOrganizer
from src.scanner import scan_directory
from src.ui.app import SmartFileOrganizerApp

app = typer.Typer(
    name="sfo",
    help="Smart File Organizer - Organisez intelligemment vos fichiers avec GLM 4.7",
    add_completion=False,
)
console = Console()


@app.command()
def main(
    path: str = typer.Option(
        str(DEFAULT_TARGET),
        "--path",
        "-p",
        help="Dossier cible à organiser",
    ),
    depth: int = typer.Option(
        0,
        "--depth",
        "-d",
        help="Profondeur d'exploration des sous-dossiers",
    ),
    undo: bool = typer.Option(
        False,
        "--undo",
        "-u",
        help="Annuler la dernière organisation",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Mode debug",
    ),
    tui: bool = typer.Option(
        True,
        "--tui/--no-tui",
        help="Utiliser l'interface TUI (défault: True)",
    ),
):
    """
    Smart File Organizer - Organisez intelligemment vos fichiers.

    Par défaut, lance l'interface TUI. Utilisez --no-tui pour le mode CLI.
    """
    # Vérifier la configuration
    if not validate_config():
        console.print(
            "[red]❌ Configuration invalide. "
            "Veuillez créer un fichier .env avec GLM_API_KEY=votre_clé[/red]"
        )
        sys.exit(1)

    # Mode Undo
    if undo:
        console.print("🔄 Annulation de la dernière organisation...")
        organizer = FileOrganizer()
        if organizer.rollback():
            console.print("[green]✓ Rollback effectué avec succès[/green]")
        else:
            console.print("[yellow]⚠️ Aucune opération à annuler[/yellow]")
        return

    # Mode TUI
    if tui:
        try:
            ui_app = SmartFileOrganizerApp()
            ui_app.run()
        except KeyboardInterrupt:
            console.print("\n[yellow]⚠️ Interruption par l'utilisateur[/yellow]")
        except Exception as e:
            console.print(f"[red]❌ Erreur: {e}[/red]")
            if verbose:
                import traceback

                console.print(traceback.format_exc())
            sys.exit(1)
    else:
        # Mode CLI simple
        console.print(f"🔍 Scan de {path}...")
        target_path = Path(path)

        try:
            result = scan_directory(target_path, depth)
            console.print(
                f"[green]✓[/green] {len(result.files)} fichiers trouvés "
                f"({result.ignored_count} exclus)"
            )
            console.print(
                f"[green]✓[/green] {result.directory_count} dossiers existants"
            )

            if verbose:
                console.print("\n📂 Fichiers trouvés:")
                for file_info in result.files[:10]:  # Afficher les 10 premiers
                    console.print(f"  - {file_info.name}")
                if len(result.files) > 10:
                    console.print(f"  ... et {len(result.files) - 10} autres")

        except Exception as e:
            console.print(f"[red]❌ Erreur: {e}[/red]")
            sys.exit(1)


if __name__ == "__main__":
    app()
