"""
config/settings.py
-------------------
Legacy shim — redirects to app.core.config.
All settings are now defined in app/core/config.py.
"""
from app.core.config import Settings, get_settings

__all__ = ["Settings", "get_settings"]
