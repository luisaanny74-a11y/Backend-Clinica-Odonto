from datetime import datetime, timezone


def utcnow() -> datetime:
    """Data/hora atual em UTC, *sem* tzinfo (formato já usado nas colunas DateTime)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
