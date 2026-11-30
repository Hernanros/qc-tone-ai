"""ModelRepo.xml parser: raw payload bytes -> list[CatalogEntry].

Pure functions — no I/O, no SQLite. Fully testable with fixture bytes.
No external dependencies — stdlib only: gzip, tarfile, io, xml.etree.ElementTree.

The ModelRepo payload is a gzip+tar archive containing a single member:
  ModelRepo.xml (~556 KB on CorOS 4.1)

Two-pass algorithm:
  Pass 1: Index all <Model> elements by id attribute -> model_map
  Pass 2: Resolve clone inheritance via _resolve_params(), build CatalogEntry objects

Clone resolution (pyquadcortex PR #45): child models declare a 'clones' attribute
pointing to a parent model id; child only declares parameter overrides. Without
resolution, ~169 cab/reverb models get wrong (empty) parameter lists.

Symbolic bounds (pyquadcortex PR #66): some parameters have symbolic min/max names
(e.g. MIN_EQ_DB, MIN_MIXER_DB). These are stored as None in min_val/max_val with
the string stored in symbolic_min/symbolic_max.

Security:
  - Payload size guard: > 2 MB raises CatalogParseError before decompression
  - ET.fromstring wrapped in try/except ET.ParseError -> raises CatalogParseError
  - tarfile.open wrapped in try/except -> raises CatalogParseError on failure
"""

import gzip
import io
import logging
import tarfile
import xml.etree.ElementTree as ET

from qcai.errors import CatalogParseError
from qcai.models import CatalogEntry, ParamSpec

logger = logging.getLogger(__name__)

_PAYLOAD_SIZE_LIMIT = 2_000_000  # 2 MB

# Archetype artist name substrings -> archetype_plugin slug
_ARCHETYPE_MAP = [
    ("Cory Wong", "cory-wong"),
    ("Tim Henson", "tim-henson"),
    ("Plini", "plini"),
    ("John Mayer", "john-mayer"),
]


def parse_model_repo_payload(payload_bytes: bytes) -> list[CatalogEntry]:
    """Parse raw ModelRepo payload bytes into a list of CatalogEntry objects.

    Pure function — no I/O, no SQLite. Testable with fixture bytes.

    Args:
        payload_bytes: Raw bytes from ModelRepoMessage.model_repo_payload.
            Expected to be a gzip+tar archive containing ModelRepo.xml.

    Returns:
        list[CatalogEntry] — one entry per <Model> element, with clone
        inheritance resolved and symbolic bounds stored as None + symbolic name.

    Raises:
        CatalogParseError: If payload is > 2 MB, cannot be decompressed/extracted,
            or the XML is malformed.
    """
    xml_bytes = _extract_xml(payload_bytes)

    xml_text = xml_bytes.decode("utf-8", errors="replace")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise CatalogParseError(f"ModelRepo.xml parse failed: {exc}") from exc

    # Pass 1: index all Model elements by id
    model_map: dict[str, ET.Element] = {}
    for elem in root.iter("Model"):
        model_id = elem.get("id")
        if model_id:
            model_map[model_id] = elem
    logger.debug("catalog_parser: indexed %d Model elements", len(model_map))

    # Pass 2: resolve inheritance and build CatalogEntry objects
    entries: list[CatalogEntry] = []
    for model_id, elem in model_map.items():
        resolved_params = _resolve_params(elem, model_map)
        entry = _build_entry(model_id, elem, resolved_params)
        entries.append(entry)

    logger.debug("catalog_parser: built %d CatalogEntry objects", len(entries))
    return entries


def _extract_xml(payload_bytes: bytes) -> bytes:
    """Decompress gzip+tar payload and extract the XML member bytes.

    Args:
        payload_bytes: Raw payload bytes (gzip+tar wrapping ModelRepo.xml).

    Returns:
        Raw XML bytes from the first archive member.

    Raises:
        CatalogParseError: If payload > 2 MB, or extraction fails.
    """
    if len(payload_bytes) > _PAYLOAD_SIZE_LIMIT:
        raise CatalogParseError(
            f"ModelRepo payload too large: {len(payload_bytes)} bytes "
            f"(limit {_PAYLOAD_SIZE_LIMIT} bytes)"
        )

    # Try gzip decompress; fall back to treating as already-decompressed
    # (matches codec.py gzip magic bytes pattern)
    try:
        inner = gzip.decompress(payload_bytes)
    except OSError:
        inner = payload_bytes  # already decompressed or not gzip-wrapped

    try:
        with tarfile.open(fileobj=io.BytesIO(inner)) as tf:
            members = tf.getmembers()
            if not members:
                raise CatalogParseError("ModelRepo archive is empty — no members found")
            member = members[0]
            file_obj = tf.extractfile(member)
            if file_obj is None:
                raise CatalogParseError(
                    f"ModelRepo archive member '{member.name}' is not a regular file"
                )
            return file_obj.read()
    except CatalogParseError:
        raise
    except Exception as exc:
        raise CatalogParseError(
            f"Failed to extract ModelRepo.xml from archive: {exc}"
        ) from exc


def _resolve_params(
    elem: ET.Element, model_map: dict[str, ET.Element]
) -> list[ParamSpec]:
    """Resolve clone inheritance before building a param list.

    If elem has a 'clones' attribute pointing to a parent id, recursively
    resolve the parent's params first, then apply this element's overrides.
    Base case (no clones): parse own params directly.

    Args:
        elem: The <Model> element to resolve params for.
        model_map: Dict mapping model id strings to their ET.Element.

    Returns:
        Fully resolved list[ParamSpec] with inheritance applied.
    """
    clone_id = elem.get("clones")
    if clone_id and clone_id in model_map:
        # Recursively resolve parent params, then apply child overrides
        parent_params = _resolve_params(model_map[clone_id], model_map)
        return _apply_replaces(parent_params, elem)
    # Base case: no clone relationship — parse own params
    return _parse_own_params(elem)


def _parse_own_params(elem: ET.Element) -> list[ParamSpec]:
    """Parse <Param> children of a <Model> element into a list of ParamSpec.

    Args:
        elem: A <Model> ET.Element whose <Param> children to parse.

    Returns:
        list[ParamSpec] sorted by param_index.
    """
    params: list[ParamSpec] = []
    for i, param_elem in enumerate(elem.findall("Param")):
        # index attribute is the wire index; fall back to enumeration position
        try:
            param_index = int(param_elem.get("index", str(i)))
        except ValueError:
            param_index = i

        param_name = param_elem.get("name", f"param_{param_index}")
        param_type = param_elem.get("type", "continuous")
        unit = param_elem.get("unit")

        min_val, symbolic_min = _parse_float_or_none(param_elem.get("min"))
        max_val, symbolic_max = _parse_float_or_none(param_elem.get("max"))
        default_val, _ = _parse_float_or_none(param_elem.get("default"))

        # enum_values: space- or comma-separated values attribute (comboBox/switch types)
        enum_raw = param_elem.get("values", "")
        enum_values: list[str] = [v.strip() for v in enum_raw.split(",") if v.strip()] if enum_raw else []

        params.append(ParamSpec(
            param_index=param_index,
            param_name=param_name,
            min_val=min_val,
            max_val=max_val,
            default_val=default_val,
            unit=unit,
            param_type=param_type,
            enum_values=enum_values,
            symbolic_min=symbolic_min,
            symbolic_max=symbolic_max,
        ))

    return sorted(params, key=lambda p: p.param_index)


def _apply_replaces(
    base_params: list[ParamSpec], child_elem: ET.Element
) -> list[ParamSpec]:
    """Overlay a child element's param overrides onto the parent's param list.

    For each <Param> in child_elem, parse it and override the matching index
    in the base_params dict. Params not referenced by the child are inherited
    unchanged from the parent.

    Args:
        base_params: Fully resolved params from the parent model.
        child_elem: The child <Model> ET.Element whose overrides to apply.

    Returns:
        list[ParamSpec] sorted by param_index with overrides applied.
    """
    # Build a mutable dict keyed on param_index from parent params
    param_dict: dict[int, ParamSpec] = {p.param_index: p for p in base_params}

    # Parse child's own params and override matching indices
    child_params = _parse_own_params(child_elem)
    for child_param in child_params:
        param_dict[child_param.param_index] = child_param

    return sorted(param_dict.values(), key=lambda p: p.param_index)


def _build_entry(
    model_id: str, elem: ET.Element, params: list[ParamSpec]
) -> CatalogEntry:
    """Build a CatalogEntry from a resolved <Model> element.

    Args:
        model_id: The string id attribute from the <Model> element.
        elem: The <Model> ET.Element.
        params: Pre-resolved list of ParamSpec (after clone inheritance).

    Returns:
        CatalogEntry with block_hash, name, category, archetype flags, and params.
    """
    name = elem.get("name", "")
    category = elem.get("category", "unknown")

    # Archetype detection: check for artist name substrings in block name
    is_archetype = False
    archetype_plugin: str | None = None
    for artist_substring, plugin_slug in _ARCHETYPE_MAP:
        if artist_substring in name:
            is_archetype = True
            archetype_plugin = plugin_slug
            break

    # block_hash: Model.id is a uint32 string in XML; fall back to 0 on non-numeric
    try:
        block_hash = int(model_id)
    except ValueError:
        logger.debug(
            "catalog_parser: non-numeric Model id %r — using block_hash=0", model_id
        )
        block_hash = 0

    return CatalogEntry(
        block_hash=block_hash,
        name=name,
        category=category,
        is_archetype=is_archetype,
        archetype_plugin=archetype_plugin,
        params=params,
    )


def _parse_float_or_none(val: str | None) -> tuple[float | None, str | None]:
    """Parse a parameter bound string to a float or symbolic name.

    Args:
        val: The raw attribute string (e.g. "0.5", "MIN_EQ_DB", or None).

    Returns:
        (float_val, None) if val is a valid float.
        (None, symbolic_name) if val cannot be parsed as float (symbolic bound).
        (None, None) if val is None.
    """
    if val is None:
        return None, None
    try:
        return float(val), None
    except ValueError:
        # Symbolic bound — store string in symbolic_min/symbolic_max
        return None, val
