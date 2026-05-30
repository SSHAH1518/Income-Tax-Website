# Redirect all imports from the old location to the new core/config module
from app.core.config import Settings, get_settings

__all__ = ["Settings", "get_settings"]
