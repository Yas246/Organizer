"""Widgets personnalisés pour l'interface TUI."""

from textual.containers import Vertical
from textual.widgets import Button, Input, ProgressBar, Static, Tree


class ConfigPanel(Vertical):
    """Panneau de configuration avec paramètres modifiables."""

    def compose(self):
        """Compose le panneau de configuration."""
        yield Static("⚙️  CONFIGURATION", classes="title")
        yield Static("📂 Target Path:", classes="label")
        yield Input(
            placeholder="C:\\Users\\...\\Desktop",
            id="path_input",
            value="",
        )
        yield Static("🔍 Scan Depth:", classes="label")
        yield Input(
            placeholder="1",
            id="depth_input",
            value="1",
            type="integer",
        )
        yield Static("📦 Batch Size:", classes="label")
        yield Input(
            placeholder="50",
            id="batch_input",
            value="50",
            type="integer",
        )
        yield Button("🔍 Scan", id="btn_scan", variant="primary")
        yield Button("🤖 Analyze", id="btn_analyze")
        yield Button("✅ Execute", id="btn_execute", variant="success")
        yield Button("↩️  Undo", id="btn_undo", variant="warning")


class PreviewPanel(Vertical):
    """Panneau d'aperçu de l'organisation proposée."""

    def compose(self):
        """Compose le panneau de preview."""
        yield Static("📁 PREVIEW", classes="title")
        yield Tree("Files", id="file_tree")
        yield Static("", id="stats")


class LogPanel(Vertical):
    """Panneau de logs temps réel."""

    def compose(self):
        """Compose le panneau de logs."""
        yield Static("📋 LOGS", classes="title")
        yield Static("", id="log_view")
        yield ProgressBar(id="progress", show_eta=True)
