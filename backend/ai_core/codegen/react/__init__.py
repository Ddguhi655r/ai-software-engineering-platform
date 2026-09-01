"""
Importing this package registers all React code generators with
GeneratorRegistry (decorator side-effect at import time).
"""

from . import page_generator  # noqa: F401
from . import component_generator  # noqa: F401
from . import service_generator  # noqa: F401
