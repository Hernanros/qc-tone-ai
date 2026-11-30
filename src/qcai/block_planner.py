"""BlockPlanner: ToneSpec-to-PresetGraph assembler.

Validates all block hashes in a ToneSpec against the BlockCatalog, checks
structural rules (must have amp, must have cab, no duplicate categories),
and assembles a PresetGraph for the codec layer.

Layer separation (T-03-02): Downward data flow only.
AI layer -> BlockPlanner -> PresetGraph -> codec layer.
The codec and protobuf modules are strictly off-limits here.

Wave 0 scope: stub only — full implementation in Wave 1/2 (plans 03-02, 03-03).
"""

from qcai.tone_spec import ToneSpec
from qcai.models import PresetGraph
from qcai.errors import ValidationError  # noqa: F401


class BlockPlanner:
    """Assembles a PresetGraph from a validated ToneSpec.

    Usage (Wave 1+):
        planner = BlockPlanner(block_catalog)
        graph = planner.assemble(spec)

    Wave 0 behavior: stubs raise NotImplementedError. BlockCatalog reference
    is stored for Wave 1/2 implementation.
    """

    def __init__(self, block_catalog):
        """Initialize BlockPlanner.

        Args:
            block_catalog: BlockCatalog instance used to validate block hashes
                           in ToneSpec against the device catalog.
        """
        self._catalog = block_catalog

    def assemble(self, spec: ToneSpec) -> PresetGraph:
        """Assemble a PresetGraph from a validated ToneSpec.

        Args:
            spec: ToneSpec with all block hashes validated against catalog.

        Returns:
            PresetGraph ready for ProtobufCodec.encode().

        Raises:
            ValidationError: ToneSpec fails structural validation
                             (no amp, no cab, duplicate categories, invalid hash).

        Note:
            Implemented in Wave 1/2 (plans 03-02, 03-03).
        """
        raise NotImplementedError("Implemented in Wave 1/2 (plans 03-02, 03-03)")

    def validate_structure(self, spec: ToneSpec) -> list[str]:
        """Validate a ToneSpec structure and return a list of violations.

        Checks:
        - At least one amp block present
        - At least one cab block present
        - No duplicate block categories (e.g. two amps)
        - All block hashes found in catalog

        Args:
            spec: ToneSpec to validate.

        Returns:
            List of violation strings. Empty list means valid.

        Note:
            Implemented in Wave 2 (plan 03-03).
        """
        raise NotImplementedError("Implemented in Wave 2 (plan 03-03)")
