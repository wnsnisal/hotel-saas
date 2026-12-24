"""Imports every module's models so Alembic can see all tables.

When you add a new models.py in a module, import it here, for example:
    from app.modules.platform import models as platform_models  # noqa: F401
"""

from app.core.db import Base

__all__ = ["Base"]
