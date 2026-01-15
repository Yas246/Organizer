# Task Checklist - Smart File Organizer

## Phase 0: Setup
- [ ] Créer la structure de dossiers du projet
- [ ] Créer `requirements.txt`
- [ ] Créer `.env.example`
- [ ] Installer les dépendances

## Phase 1: Core Modules
- [ ] Implémenter `config.py`
- [ ] Implémenter `scanner.py`
  - [ ] Classe `FileInfo` dataclass
  - [ ] Fonction `scan_directory()`
  - [ ] Filtrage des fichiers exclus
- [ ] Implémenter `analyzer.py`
  - [ ] Classe `FileAnalyzer`
  - [ ] Méthode de batching
  - [ ] Construction du prompt optimisé
  - [ ] Parsing de la réponse JSON

## Phase 2: Interface TUI
- [ ] Créer `ui/styles.tcss` - Styles CSS Textual
- [ ] Implémenter `ui/widgets.py`
  - [ ] ConfigPanel avec inputs modifiables
  - [ ] PreviewPanel avec arborescence
  - [ ] LogPanel avec logs temps réel
- [ ] Implémenter `ui/app.py`
  - [ ] Application principale
  - [ ] Bindings clavier
  - [ ] Event handlers

## Phase 3: File Operations
- [ ] Implémenter `organizer.py`
  - [ ] Création des dossiers
  - [ ] Déplacement des fichiers
  - [ ] Gestion des conflits
  - [ ] Logging pour rollback
  - [ ] Fonction rollback

## Phase 4: Integration
- [ ] Implémenter `main.py` - Point d'entrée
- [ ] Créer `README.md`
- [ ] Tests manuels sur le Bureau
- [ ] Ajustements et corrections

