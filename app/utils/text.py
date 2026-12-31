def like(word: str) -> str:
    """Motif LIKE « contient », caractères spéciaux neutralisés (échappement `\\`)."""
    escaped = word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"
