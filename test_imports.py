"""Test des imports."""

print("Testing imports...")

try:
    print("1. Importing config...")
    from src.config import validate_config
    print("   ✓ Config OK")
except Exception as e:
    print(f"   ✗ Config error: {e}")

try:
    print("2. Importing scanner...")
    from src.scanner import scan_directory
    print("   ✓ Scanner OK")
except Exception as e:
    print(f"   ✗ Scanner error: {e}")

try:
    print("3. Importing analyzer...")
    from src.analyzer import FileAnalyzer
    print("   ✓ Analyzer OK")
except Exception as e:
    print(f"   ✗ Analyzer error: {e}")

try:
    print("4. Importing organizer...")
    from src.organizer import FileOrganizer
    print("   ✓ Organizer OK")
except Exception as e:
    print(f"   ✗ Organizer error: {e}")

try:
    print("5. Importing UI...")
    from src.ui.app import SmartFileOrganizerApp
    print("   ✓ UI OK")
except Exception as e:
    print(f"   ✗ UI error: {e}")
    import traceback
    traceback.print_exc()

print("\nAll tests completed!")
