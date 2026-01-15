"""Application TUI principale Smart File Organizer."""

from datetime import datetime
from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer, Header, Input, Static, Tree

from src.analyzer import FileAnalyzer
from src.config import DEFAULT_TARGET
from src.organizer import FileOrganizer
from src.scanner import ScanResult, scan_directory
from src.ui.widgets import ConfigPanel, LogPanel, PreviewPanel


class SmartFileOrganizerApp(App):
    """Application TUI principale."""

    CSS_PATH = "styles.tcss"

    BINDINGS = [
        ("q", "quit", "Quitter"),
        ("s", "scan", "Scanner"),
        ("a", "analyze", "Analyser"),
        ("e", "execute", "Exécuter"),
        ("u", "undo", "Annuler"),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.scan_result: ScanResult | None = None
        self.org_plan = None
        self.target_path = DEFAULT_TARGET
        self.log_lines = []

    def compose(self) -> ComposeResult:
        """Compose l'interface."""
        yield Header(show_clock=True)
        with Horizontal():
            yield ConfigPanel(id="config")
            yield PreviewPanel(id="preview")
        yield LogPanel(id="logs")
        yield Footer()

    def on_mount(self) -> None:
        """Initialisation au montage de l'app."""
        self.add_log("🚀 Smart File Organizer démarré")
        self.add_log(f"📂 Dossier par défaut: {DEFAULT_TARGET}")

        # Set le path input par défaut
        path_input = self.query_one("#path_input", Input)
        path_input.value = str(DEFAULT_TARGET)

    def add_log(self, message: str) -> None:
        """Ajoute un message dans les logs."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_line = f"[{timestamp}] {message}"
        self.log_lines.append(log_line)

        # Garder seulement les 100 dernières lignes
        if len(self.log_lines) > 100:
            self.log_lines = self.log_lines[-100:]

        # Mettre à jour l'affichage
        try:
            log_view = self.query_one("#log_view", Static)
            log_view.update("\n".join(self.log_lines))
        except:
            pass  # Le widget n'est peut-être pas encore monté

    async def on_button_pressed(self, event) -> None:
        """Gère les clics sur les boutons."""
        button_id = event.button.id

        if button_id == "btn_scan":
            await self.action_scan()
        elif button_id == "btn_analyze":
            await self.action_analyze()
        elif button_id == "btn_execute":
            await self.action_execute()
        elif button_id == "btn_undo":
            await self.action_undo()

    async def action_scan(self) -> None:
        """Action de scan."""
        try:
            # Récupérer le path
            path_input = self.query_one("#path_input", Input)
            path_str = path_input.value.strip()
            if not path_str:
                path_str = str(DEFAULT_TARGET)

            target_path = Path(path_str)

            # Récupérer la profondeur
            depth_input = self.query_one("#depth_input", Input)
            try:
                depth = int(depth_input.value or "0")
            except ValueError:
                depth = 0

            self.add_log(f"🔍 Scanning: {target_path}")

            # Scanner
            self.scan_result = scan_directory(target_path, depth)

            self.add_log(
                f"✓ Found {len(self.scan_result.files)} files "
                f"({self.scan_result.ignored_count} shortcuts excluded)"
            )
            self.add_log(
                f"✓ Found {self.scan_result.directory_count} existing folders"
            )

        except Exception as e:
            self.add_log(f"❌ Error during scan: {e}")

    async def action_analyze(self) -> None:
        """Action d'analyse."""
        if not self.scan_result or not self.scan_result.files:
            self.add_log("⚠️ No files to analyze. Please scan first.")
            return

        try:
            # Récupérer le batch size
            batch_input = self.query_one("#batch_input", Input)
            try:
                batch_size = int(batch_input.value or "50")
            except ValueError:
                batch_size = 50

            # Analyser
            analyzer = FileAnalyzer()
            self.org_plan = analyzer.analyze_files(
                self.scan_result.files, batch_size
            )

            # Compter les fichiers organisés
            files_organized = sum(len(files) for files in self.org_plan.folders.values())

            self.add_log(
                f"✓ Analysis complete - {len(self.org_plan.folders)} folders proposed"
            )
            self.add_log(
                f"📊 Files organized: {files_organized}/{len(self.scan_result.files)}"
            )
            if files_organized < len(self.scan_result.files):
                self.add_log(
                    f"⚠️  Missing {len(self.scan_result.files) - files_organized} files!"
                )

            # Afficher dans le tree
            self._update_preview_tree()

        except Exception as e:
            self.add_log(f"❌ Error during analysis: {e}")

    async def action_execute(self) -> None:
        """Action d'exécution."""
        if not self.org_plan:
            self.add_log("⚠️ No organization plan. Please analyze first.")
            return

        try:
            self.add_log("⚙️ Executing organization...")

            organizer = FileOrganizer()
            result = organizer.execute_plan(
                self.org_plan, self.scan_result.files, self.target_path
            )

            self.add_log(f"✓ Organization complete: {result.operations_count} operations")

            if result.errors:
                self.add_log(f"⚠️ {len(result.errors)} errors encountered")
                for error in result.errors:
                    self.add_log(f"  - {error}")

        except Exception as e:
            self.add_log(f"❌ Error during execution: {e}")

    async def action_undo(self) -> None:
        """Action d'annulation."""
        try:
            organizer = FileOrganizer()
            success = organizer.rollback()

            if success:
                self.add_log("✓ Rollback successful")
            else:
                self.add_log("⚠️ No operations to rollback")

        except Exception as e:
            self.add_log(f"❌ Error during rollback: {e}")

    def _update_preview_tree(self) -> None:
        """Met à jour l'arborescence de preview."""
        tree = self.query_one("#file_tree", Tree)
        tree.clear()

        if not self.org_plan:
            return

        # Ajouter les dossiers
        root = tree.root
        for folder_name, files in self.org_plan.folders.items():
            folder_node = root.add(f"📂 {folder_name} ({len(files)} files)")
            for file_name in files:
                folder_node.add_leaf(f"📄 {file_name}")

        # Mettre à jour les stats
        stats = self.query_one("#stats", Static)
        total_files = sum(len(files) for files in self.org_plan.folders.values())
        stats.update(
            f"📊 Stats: {total_files} files | {len(self.org_plan.folders)} folders | "
            f"{self.org_plan.api_calls_used} API calls"
        )
