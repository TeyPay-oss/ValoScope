"""Version und Update-Quelle. Für ein Release nur __version__ erhöhen und einen Tag v<version> pushen."""
__version__ = "0.1.0"

# GitHub-Repository "besitzer/name", aus dem Updates geladen werden.
# Leer lassen, solange es noch kein öffentliches Repo gibt (dann ist die Update-Prüfung aus).
GITHUB_REPO = "TeyPay-oss/ValoScope"

EXE_ASSET = "ValoScope.exe"
SHA_ASSET = "ValoScope.exe.sha256"
