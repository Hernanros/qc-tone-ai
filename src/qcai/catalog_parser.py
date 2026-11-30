"""ModelRepo.xml parser: raw payload bytes -> list[CatalogEntry].

Pure functions — no I/O, no SQLite. Fully testable with fixture bytes.
No external dependencies — stdlib only: gzip, tarfile, io, xml.etree.ElementTree.

The ModelRepo payload is a gzip+tar archive containing a single member:
  ModelRepo.xml (~691 KB on CorOS 4.1 confirmed from live device)

XML structure (confirmed from live device dump 2026-11-30):

  <Models>
    <Category id="N" name="Guitar Amplifier">
      <Model id="123" name="Block Name" clones="456"? ...>
        <Padding .../>
        <Parameter name="GAIN" defaultValue="5" min="0" max="10" type="float" units="" displayPos="N"? replaces="N"? .../>
        ...
      </Model>
      ...
    </Category>
    ...
  </Models>

Key discoveries vs original assumptions:
  - Root element: <Models> (not <ModelRepo>)
  - Category: from parent <Category name="..."> element (NOT an attribute on <Model>)
  - Parameters: <Parameter> tag (NOT <Param>)
  - Default value: defaultValue attribute (NOT default)
  - Wire index: XML element position 0..N (NOT an index attribute)
  - displayPos: UI display order only (NOT wire index)
  - replaces="N": used on clone child params to identify which parent param to override
    by its wire position (N = position in parent's param list)
  - clones="ID": Model attribute pointing to parent model id (same as originally assumed)

Two-pass algorithm:
  Pass 1: Index all <Model> elements by id attribute -> model_map, category_map
  Pass 2: Resolve clone inheritance via _resolve_params(), build CatalogEntry objects

Clone resolution (pyquadcortex PR #45): child models declare a 'clones' attribute
pointing to a parent model ID; child only declares parameter overrides. Without
resolution, ~169 cab/reverb models get wrong (empty) parameter lists.

The replaces="N" attribute on a child <Parameter> indicates which positional index
in the parent's param list to override (0-based wire index).

Symbolic bounds (pyquadcortex PR #66): some parameters have symbolic min/max names
(e.g. MIN_EQ_DB, MIN_MIXER_DB) rather than numbers. These are stored as None in
min_val/max_val with the string stored in symbolic_min/symbolic_max.

Category normalization: <Category name="Guitar Amplifier"> is mapped to the slug
"amp"; "Guitar Overdrive" -> "drive", etc. This normalizes human-readable category
names into consistent short strings for catalog queries.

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

# Normalize <Category name="..."> to short slug for catalog queries.
# Partial-match keys: if the name startswith the key, use the slug.
# Order matters: more specific first.
_CATEGORY_SLUG_MAP = [
    # Exact or startswith matches — most specific first
    ("Guitar Amplifier",  "amp"),
    ("Bass Amplifier",    "bass-amp"),
    ("Guitar Overdrive",  "drive"),
    ("Bass Overdrive",    "bass-drive"),
    ("Cabsim Guitar",     "cab"),
    ("Cabsim Bass",       "cab"),
    ("Neural Capture",    "capture"),
    ("Equalizer",         "eq"),
    ("Compressor",        "compressor"),
    ("Delay",             "delay"),
    ("Modulation",        "modulation"),
    ("Reverb",            "reverb"),
    ("Wah",               "wah"),
    ("Filter",            "filter"),
    ("Pitch",             "pitch"),
    ("Utility",           "utility"),
    ("FX Loop",           "fx-loop"),
    ("Splitter",          "splitter"),
    ("Mixer",             "mixer"),
    ("Morph",             "morph"),
    ("Loopers",           "looper"),
    ("Synth",             "synth"),
    ("IRLoaders",         "ir-loader"),
]


def _normalize_category(raw_name: str) -> str:
    """Map a <Category name="..."> string to a short slug.

    Falls back to a lowercased, whitespace-stripped version of the name if
    no prefix match is found in _CATEGORY_SLUG_MAP.

    Args:
        raw_name: The name attribute value from a <Category> element.

    Returns:
        Normalized category slug (e.g. "amp", "drive", "cab").
    """
    for prefix, slug in _CATEGORY_SLUG_MAP:
        if raw_name.startswith(prefix):
            return slug
    # Fallback: lowercase slug derived from the raw name
    return raw_name.lower().replace(" ", "-")


def parse_model_repo_payload(payload_bytes: bytes) -> list[CatalogEntry]:
    """Parse raw ModelRepo payload bytes into a list of CatalogEntry objects.

    Pure function — no I/O, no SQLite. Testable with fixture bytes.

    The payload is a gzip+tar archive containing a single member: ModelRepo.xml.
    The XML structure uses <Category> elements as containers for <Model> elements,
    with <Parameter> children describing each block's parameters.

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

    # Pass 1: index all Model elements by id, also record their category
    # Supports both real XML structure (<Category><Model>) and simplified fixture
    # structure (<ModelRepo><Model category="amp">).
    model_map: dict[str, ET.Element] = {}
    category_map: dict[str, str] = {}  # model_id -> category slug

    # Real XML: Models root with Category children
    for category_elem in root.iter("Category"):
        raw_category_name = category_elem.get("name", "unknown")
        cat_slug = _normalize_category(raw_category_name)
        for model_elem in category_elem.findall("Model"):
            model_id = model_elem.get("id")
            if model_id:
                model_map[model_id] = model_elem
                category_map[model_id] = cat_slug

    # Simplified fixture format: <ModelRepo><Model category="amp"> (no Category wrapper)
    # Also handles any Model elements that weren't inside a Category (edge cases)
    for model_elem in root.findall("Model"):
        model_id = model_elem.get("id")
        if model_id and model_id not in model_map:
            model_map[model_id] = model_elem
            # In fixture format, category is an attribute on the Model element
            raw_cat = model_elem.get("category", "unknown")
            category_map[model_id] = raw_cat

    logger.debug("catalog_parser: indexed %d Model elements", len(model_map))

    # Pass 2: resolve inheritance and build CatalogEntry objects
    entries: list[CatalogEntry] = []
    for model_id, elem in model_map.items():
        resolved_params = _resolve_params(elem, model_map)
        category = category_map.get(model_id, "unknown")
        entry = _build_entry(model_id, elem, resolved_params, category)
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

    Clone resolution uses the replaces="N" attribute on child <Parameter> elements
    to identify which wire position in the parent's param list to override.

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
    """Parse <Parameter> (or legacy <Param>) children of a <Model> element.

    Supports two XML formats:
    - Real device XML: <Parameter name="GAIN" defaultValue="5" min="0" max="10" type="float" .../>
    - Simplified fixture XML: <Param index="0" name="Gain" default="0.5" min="0" max="1" .../>

    Wire index is the XML element position (0-based). The index/displayPos attributes
    are NOT the wire index — they are display ordering hints.

    Args:
        elem: A <Model> ET.Element whose <Parameter> or <Param> children to parse.

    Returns:
        list[ParamSpec] with param_index = XML element position (wire order).
    """
    params: list[ParamSpec] = []

    # Try real XML format (<Parameter>) first; fall back to fixture format (<Param>)
    param_children = elem.findall("Parameter")
    if not param_children:
        param_children = elem.findall("Param")

    for wire_index, param_elem in enumerate(param_children):
        param_name = param_elem.get("name", f"param_{wire_index}")
        param_type = param_elem.get("type", "continuous")
        unit = param_elem.get("units") or param_elem.get("unit")  # real: units; fixture: unit

        # Real XML: defaultValue; fixture XML: default
        default_raw = param_elem.get("defaultValue") or param_elem.get("default")
        min_raw = param_elem.get("min")
        max_raw = param_elem.get("max")

        min_val, symbolic_min = _parse_float_or_none(min_raw)
        max_val, symbolic_max = _parse_float_or_none(max_raw)
        default_val, _ = _parse_float_or_none(default_raw)

        # enum_values: stepNames (real XML) or values (fixture)
        step_names = param_elem.get("stepNames", "")
        values_raw = param_elem.get("values", "")
        enum_raw = step_names or values_raw
        enum_values: list[str] = [v.strip() for v in enum_raw.split(",") if v.strip()] if enum_raw else []

        # Fixture format: index attribute can override wire position for explicit ordering
        # (used by the synthetic fixture's <Param index="0" ...> elements)
        explicit_index = param_elem.get("index")
        if explicit_index is not None:
            try:
                param_index = int(explicit_index)
            except ValueError:
                param_index = wire_index
        else:
            # Real XML: wire_index is the position in the XML (0, 1, 2...)
            param_index = wire_index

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

    Uses the replaces="N" attribute on each child <Parameter> to identify which
    wire index in the parent param list to override. If no replaces attribute is
    present, falls back to matching by XML position (fixture format compatibility).

    Args:
        base_params: Fully resolved params from the parent model.
        child_elem: The child <Model> ET.Element whose overrides to apply.

    Returns:
        list[ParamSpec] sorted by param_index with overrides applied.
    """
    # Build a mutable dict keyed on param_index from parent params
    param_dict: dict[int, ParamSpec] = {p.param_index: p for p in base_params}

    # Try real XML format (<Parameter>) first; fall back to fixture format (<Param>)
    param_children = child_elem.findall("Parameter")
    if not param_children:
        param_children = child_elem.findall("Param")

    for child_pos, param_elem in enumerate(param_children):
        # Real XML uses replaces="N" to identify which parent param to override
        replaces_raw = param_elem.get("replaces")
        if replaces_raw is not None:
            try:
                target_index = int(replaces_raw)
            except ValueError:
                target_index = child_pos
        else:
            # Fixture format: index attribute or position-based
            explicit_index = param_elem.get("index")
            if explicit_index is not None:
                try:
                    target_index = int(explicit_index)
                except ValueError:
                    target_index = child_pos
            else:
                target_index = child_pos

        param_name = param_elem.get("name", f"param_{target_index}")
        param_type = param_elem.get("type", "continuous")
        unit = param_elem.get("units") or param_elem.get("unit")

        default_raw = param_elem.get("defaultValue") or param_elem.get("default")
        min_raw = param_elem.get("min")
        max_raw = param_elem.get("max")

        min_val, symbolic_min = _parse_float_or_none(min_raw)
        max_val, symbolic_max = _parse_float_or_none(max_raw)
        default_val, _ = _parse_float_or_none(default_raw)

        step_names = param_elem.get("stepNames", "")
        values_raw = param_elem.get("values", "")
        enum_raw = step_names or values_raw
        enum_values: list[str] = [v.strip() for v in enum_raw.split(",") if v.strip()] if enum_raw else []

        param_dict[target_index] = ParamSpec(
            param_index=target_index,
            param_name=param_name,
            min_val=min_val,
            max_val=max_val,
            default_val=default_val,
            unit=unit,
            param_type=param_type,
            enum_values=enum_values,
            symbolic_min=symbolic_min,
            symbolic_max=symbolic_max,
        )

    return sorted(param_dict.values(), key=lambda p: p.param_index)


def _build_entry(
    model_id: str, elem: ET.Element, params: list[ParamSpec], category: str
) -> CatalogEntry:
    """Build a CatalogEntry from a resolved <Model> element.

    Args:
        model_id: The string id attribute from the <Model> element.
        elem: The <Model> ET.Element.
        params: Pre-resolved list of ParamSpec (after clone inheritance).
        category: Normalized category slug (from parent <Category> element
            or from Model's category attribute in fixture format).

    Returns:
        CatalogEntry with block_hash, name, category, archetype flags, and params.
    """
    name = elem.get("name", "")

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
