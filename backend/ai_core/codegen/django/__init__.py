"""
Importing this package registers all Django code generators with
GeneratorRegistry (each module below registers itself via the
@GeneratorRegistry.register(...) decorator at import time).
"""

from . import model_generator  # noqa: F401
from . import serializer_generator  # noqa: F401
from . import view_generator  # noqa: F401
from . import urls_generator  # noqa: F401
from . import tests_generator  # noqa: F401
