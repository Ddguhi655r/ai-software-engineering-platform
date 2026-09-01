"""
Importing ai_core.codegen ensures all concrete generators are registered
with GeneratorRegistry, since registration is a decorator side-effect
that only runs once each generator module has actually been imported.
"""

from . import django  # noqa: F401
from . import fastapi  # noqa: F401
from . import react  # noqa: F401
