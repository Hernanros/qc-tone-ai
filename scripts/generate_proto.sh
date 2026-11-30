#!/usr/bin/env bash
# Generate Python protobuf bindings from vendored .proto files.
#
# Run from the project root:
#   bash scripts/generate_proto.sh
#
# Requires grpcio-tools>=1.83.0 (declared as a dev dependency in pyproject.toml).
# Run `uv sync --extra dev` first if the venv is missing grpcio-tools.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_ROOT}"

echo "Generating protobuf bindings..."
uv run python -m grpc_tools.protoc \
  -I src/qcai/proto \
  --python_out=src/qcai/proto \
  --pyi_out=src/qcai/proto \
  src/qcai/proto/Preset.proto \
  src/qcai/proto/ProductionAutomation.proto

echo "Done. Generated files:"
ls -la src/qcai/proto/*_pb2*.py src/qcai/proto/*_pb2*.pyi 2>/dev/null || true
