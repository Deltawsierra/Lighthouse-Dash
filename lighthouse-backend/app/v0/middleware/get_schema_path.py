from app.core.settings import get_settings


def get_schema():
    settings = get_settings()
    return settings.SCHEMA


def get_catalog():
    settings = get_settings()
    return settings.DATABASE


def get_schema_path():
    settings = get_settings()
    return f"{settings.DATABASE}.{settings.SCHEMA}"
