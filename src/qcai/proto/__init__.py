"""Vendored protobuf schema and generated bindings for the Quad Cortex protocol.

The generated _pb2.py files use bare module imports (e.g. `import Preset_pb2`).
Adding this package directory to sys.path allows cross-file imports between
the generated files to resolve correctly when imported as a package.
"""

import os
import sys

# Allow generated _pb2.py files to import each other by bare module name.
_proto_dir = os.path.dirname(__file__)
if _proto_dir not in sys.path:
    sys.path.insert(0, _proto_dir)
