"""BlockPlanner: ToneSpec-to-PresetGraph assembler.

Validates all block hashes in a ToneSpec against the BlockCatalog, checks
param ranges, and assembles a PresetGraph for the codec layer.

Layer separation (T-03-02): Downward data flow only.
AI layer -> BlockPlanner -> PresetGraph -> codec layer.
The codec and protobuf modules are strictly off-limits here.

Wave 1 scope (plan 03-02): hash validation, param range check, expression
pedal wiring, and stomp assignment construction.
Wave 2 scope (plan 03-03): validate_structure() structural checks and retry loop.
"""

import collections

from qcai.tone_spec import ToneSpec
from qcai.models import PresetGraph, BlockGraph, ChainGraph, ParamGraph, StompAssignment
from qcai.errors import ValidationError, BlockNotFoundError

# Port routing constants (pyquadcortex/protocol/enums.py values, confirmed from source)
_PORT_IN_INPUT_1 = 1    # Guitar/instrument input jack 1
_PORT_IN_PREV_ROW = 7   # Receive from the previous row's output (series chain)
_PORT_OUT_EMPTY = 0     # No physical output jack; signal is tapped by PREV_ROW on next row
_PORT_OUT_MULTIPLE = 19 # Multi-Out (factory preset standard — sends to all physical outputs)


class BlockPlanner:
    """Assembles a PresetGraph from a validated ToneSpec.

    Usage:
        planner = BlockPlanner(block_catalog)
        graph = planner.assemble(spec)

    Hash validation (T-03-03):
        Every block hash in the ToneSpec (amp, cab, every effect) is validated
        against the BlockCatalog via lookup_by_hash() before any BlockGraph is
        constructed. ValidationError is raised immediately on the first miss.

    Param range validation (T-03-04):
        Every float_value in [0.0, 1.0] — values outside this range raise
        ValidationError before PresetGraph assembly.

    Layer separation:
        Strictly excluded: codec and generated protobuf bindings.
        The grep gate in plan 03-01-02 is permanent.
    """

    def __init__(self, block_catalog):
        """Initialize BlockPlanner.

        Args:
            block_catalog: BlockCatalog instance used to validate block hashes.
        """
        self.catalog = block_catalog

    # Exact catalog category names (from BlockCatalog.list_categories() on live DB)
    _DEFAULT_PRE_CATEGORIES = ["drive", "compressor", "wah", "eq"]
    _DEFAULT_POST_CATEGORIES = [["reverb"], ["delay"]]

    # Scene color palette indices (1-8). The QC uses small integers, not raw ARGB.
    # 0 = no color / stomp mode. Non-zero signals "this scene is configured."
    _SCENE_COLORS = [1, 2, 3, 4, 5, 6, 7, 8]

    # Fixed column positions for the spaced layout.
    # Leaves gaps so the user can manually insert blocks in Cortex Control:
    #   cols 0-2: pre-amp effects (up to 3), gaps visible between them
    #   col  3  : amp (fixed)
    #   col  4  : cab (fixed)
    #   col  5  : empty — space for EQ, gate, or mod insertion
    #   cols 6-7: post-amp effects (up to 2)
    _AMP_COL = 3
    _CAB_COL = 4
    _POST_START_COL = 6  # leave col 5 empty as an insertion gap

    # Map LLM-generated common names to actual catalog category strings.
    # Catalog categories: amp, bass-amp, bass-drive, cab, capture, compressor,
    # delay, drive, eq, filter, modulation, pitch, reverb, wah, (and routing/util)
    _CATEGORY_ALIASES: dict[str, str] = {
        # drive variants
        "overdrive": "drive",
        "od": "drive",
        "distortion": "drive",
        "dist": "drive",
        "fuzz": "drive",
        "boost": "drive",
        "preamp": "drive",
        "gain": "drive",
        # modulation variants
        "chorus": "modulation",
        "flanger": "modulation",
        "phaser": "modulation",
        "tremolo": "modulation",
        "vibrato": "modulation",
        "mod": "modulation",
        # pitch variants
        "shimmer": "pitch",
        "octave": "pitch",
        "harmonizer": "pitch",
        "detune": "pitch",
        # reverb variants
        "room": "reverb",
        "hall": "reverb",
        "spring": "reverb",
        "plate": "reverb",
        "shimmer reverb": "reverb",
        # delay variants
        "echo": "delay",
        "tape delay": "delay",
        "ping pong": "delay",
        # gate/noise
        "noise gate": "inputgatecontrol",
        "gate": "inputgatecontrol",
        "noise": "inputgatecontrol",
    }

    def _canonical_category(self, raw: str) -> str:
        """Normalize an LLM category name to the nearest catalog category."""
        clean = raw.lower().strip()
        return self._CATEGORY_ALIASES.get(clean, clean)

    def _resolve_effect_hashes(self, spec: ToneSpec) -> None:
        """Resolve effect category names to block hashes from catalog.

        Any EffectSpec with block_hash==0 (LLM-specified by category name only)
        gets its hash resolved via canonical category → catalog.lookup_by_category().
        Effects whose category has no catalog match are removed (auto-fill compensates).
        Modifies spec.effects in place.
        """
        resolved = []
        for effect in spec.effects:
            if effect.block_hash != 0:
                resolved.append(effect)
                continue
            cat = self._canonical_category(effect.category)
            effect.category = cat  # normalize for downstream bypass pattern matching
            entries = self.catalog.lookup_by_category(cat)
            if entries:
                effect.block_hash = entries[0].block_hash
                resolved.append(effect)
            # else: unknown/routing category — drop silently
        spec.effects[:] = resolved

    def _fill_default_effects(self, spec: ToneSpec) -> None:
        """Ensure at least 1 pre-amp and 2 post-amp effects exist.

        Called after _resolve_effect_hashes(). Adds missing essentials from
        catalog using exact category names. Modifies spec.effects in place.
        """
        from qcai.tone_spec import EffectSpec
        existing_cats = {e.category for e in spec.effects}
        has_pre = any(e.position == "pre" for e in spec.effects)

        # Guarantee 1 pre-amp (drive first, then compressor fallback)
        if not has_pre:
            for cat in self._DEFAULT_PRE_CATEGORIES:
                entries = self.catalog.lookup_by_category(cat)
                if entries:
                    spec.effects.append(EffectSpec(
                        block_hash=entries[0].block_hash,
                        category=cat,
                        position="pre",
                    ))
                    existing_cats.add(cat)
                    break

        # Guarantee reverb and delay post-amp
        for cat_group in self._DEFAULT_POST_CATEGORIES:
            if any(c in existing_cats for c in cat_group):
                continue
            for cat in cat_group:
                entries = self.catalog.lookup_by_category(cat)
                if entries:
                    spec.effects.append(EffectSpec(
                        block_hash=entries[0].block_hash,
                        category=cat,
                        position="post",
                    ))
                    existing_cats.add(cat)
                    break

    def assemble(self, spec: ToneSpec) -> PresetGraph:
        """Assemble a PresetGraph from a ToneSpec with full hash and param validation.

        Validation sequence (T-03-03, T-03-04):
            1. Validate amp_hash via catalog.lookup_by_hash()
            2. Validate cab_hash via catalog.lookup_by_hash()
            3. If spec.effects is empty, auto-fill defaults from catalog
            4. Validate every effect.block_hash via catalog.lookup_by_hash()
            5. Range-check all param float_values in [0.0, 1.0]
            6. Build BlockGraph list (pre → amp → cab → post)
            7. Wire expression pedal into target block's params
            8. Build stomp_assignments from stomp_groups
            9. Return PresetGraph

        Args:
            spec: ToneSpec with all block hashes and parameters.

        Returns:
            PresetGraph ready for ProtobufCodec.encode().

        Raises:
            ValidationError: Any hash is not in catalog, or any param float_value
                             is outside [0.0, 1.0].
        """
        # --- Step 1: Validate amp_hash (T-03-03) ---
        try:
            self.catalog.lookup_by_hash(spec.amp_hash)
        except BlockNotFoundError:
            raise ValidationError(
                f"Amp hash 0x{spec.amp_hash:08X} not in catalog"
            )

        # --- Step 2: Validate cab_hash (T-03-03) ---
        try:
            self.catalog.lookup_by_hash(spec.cab_hash)
        except BlockNotFoundError:
            raise ValidationError(
                f"Cab hash 0x{spec.cab_hash:08X} not in catalog"
            )

        # --- Step 3a: Resolve category names → hashes for LLM-specified effects ---
        self._resolve_effect_hashes(spec)

        # --- Step 3b: Fill any missing pre/post effects from catalog defaults ---
        self._fill_default_effects(spec)

        # --- Step 4: Validate all effect hashes (T-03-03) ---
        for effect in spec.effects:
            try:
                self.catalog.lookup_by_hash(effect.block_hash)
            except BlockNotFoundError:
                raise ValidationError(
                    f"Effect hash 0x{effect.block_hash:08X} not in catalog "
                    f"(category={effect.category})"
                )

        # --- Step 5: Range-check all param float_values (T-03-04) ---
        for effect in spec.effects:
            for p in effect.params:
                if p.value < 0.0 or p.value > 1.0:
                    raise ValidationError(
                        f"param_index={p.param_index} value={p.value} out of range "
                        f"[0.0, 1.0] for block 0x{effect.block_hash:08X}"
                    )

        # --- Step 6: Build BlockGraph list with spaced layout ---
        # Spaced layout (8 columns total, 0-7):
        #   cols 0..N-1 : pre-amp effects (packed left, max 3)
        #   col  3      : amp (fixed — leaves gap(s) before it for user additions)
        #   col  4      : cab (fixed)
        #   col  5      : intentionally empty (insert EQ, gate, mod here)
        #   cols 6..7   : post-amp effects (packed from col 6)
        # This gives the user visible empty slots to drag blocks into Cortex Control.
        pre_effects = [e for e in spec.effects if e.position == "pre"]
        post_effects = [e for e in spec.effects if e.position != "pre"]

        amp_col = self._AMP_COL
        cab_col = self._CAB_COL

        def _build_effect(effect: "EffectSpec", col: int) -> "BlockGraph":
            params = [ParamGraph(index=p.param_index, float_value=p.value) for p in effect.params]
            return BlockGraph(model_hash=effect.block_hash, column=col, params=params)

        # 2-row series layout using QC inter-row port routing:
        #   Row 0 (pre-effects): in=INPUT_1 (guitar), out=EMPTY (feeds row 1 internally)
        #   Row 1 (amp+cab+post): in=PREV_ROW (receives row 0 output), out=MULTIPLE (main out)
        # Column positions are shared visually: pre at 0-2 on row 0;
        # amp at 3, cab at 4, gap at 5, post at 6-7 on row 1.
        # When no pre-effects exist, single row: in=INPUT_1, out=MULTIPLE.
        pre_blocks = [_build_effect(e, i) for i, e in enumerate(pre_effects)]
        amp_block = BlockGraph(model_hash=spec.amp_hash, column=amp_col, params=[])
        cab_block = BlockGraph(model_hash=spec.cab_hash, column=cab_col, params=[])
        post_blocks = [_build_effect(e, self._POST_START_COL + i) for i, e in enumerate(post_effects)]
        main_blocks = [amp_block, cab_block] + post_blocks

        if pre_blocks:
            chains = [
                ChainGraph(row=0, in_portid=_PORT_IN_INPUT_1, out_portid=_PORT_OUT_EMPTY,
                           blocks=pre_blocks),
                ChainGraph(row=1, in_portid=_PORT_IN_PREV_ROW, out_portid=_PORT_OUT_MULTIPLE,
                           blocks=main_blocks),
            ]
            _pre_row, _main_row = 0, 1
        else:
            chains = [
                ChainGraph(row=0, in_portid=_PORT_IN_INPUT_1, out_portid=_PORT_OUT_MULTIPLE,
                           blocks=main_blocks),
            ]
            _pre_row, _main_row = 0, 0

        # --- Step 6: Build metadata and PresetGraph ---
        if spec.name:
            preset_name = spec.name[:32]
        elif spec.tone_description:
            preset_name = spec.tone_description[:32]
        else:
            preset_name = "AI Preset"

        scene_labels = [s.name for s in spec.scene_config] if spec.scene_config else [""] * 8
        while len(scene_labels) < 8:
            scene_labels.append("")
        scene_labels = scene_labels[:8]

        graph = PresetGraph(
            name=preset_name,
            chains=chains,
            scene_labels=scene_labels,
            scene_colors=list(self._SCENE_COLORS),
        )

        # --- Step 6b: Auto-generate scene bypass patterns ---
        # pre effects (drives): on in scenes 1,2,5,7 (crunchy), off in 0,3,4,6 (clean)
        # reverb:               on in all scenes except 7 (dry crunch)
        # delay:                on in scenes 0,2,4,5,6 (ambient/full), off in 1,3,7
        # other post effects:   on in scenes 0,3,4,5, off in 1,2,6,7
        # True = bypassed (effect OFF), False = active (effect ON)
        PRE_BYPASS   = [True,  False, False, True,  True,  False, True,  False]
        REV_BYPASS   = [False, False, False, False, False, False, False, True ]
        DELAY_BYPASS = [False, True,  False, True,  False, False, False, True ]
        OTHER_BYPASS = [False, True,  True,  False, False, False, True,  True ]

        from qcai.models import SceneBypassState
        bstate = SceneBypassState()

        # Amp and cab are intentionally NOT added to bypass_state.
        # A block with no bypass entry is always ON by default — no lock icon.
        # Adding ALWAYS_ON entries puts them under scene-mode lock, making the
        # amp appear disabled in the UI even though it's technically active.

        reverb_seen = False
        delay_seen = False
        bstate.rows.setdefault(_pre_row, {})
        bstate.rows.setdefault(_main_row, {})
        for block in pre_blocks:
            bstate.rows[_pre_row][block.column] = list(PRE_BYPASS)
        for effect, block in zip(post_effects, post_blocks):
            cat = effect.category.lower()
            if "reverb" in cat and not reverb_seen:
                bstate.rows[_main_row][block.column] = list(REV_BYPASS)
                reverb_seen = True
            elif "delay" in cat and not delay_seen:
                bstate.rows[_main_row][block.column] = list(DELAY_BYPASS)
                delay_seen = True
            else:
                bstate.rows[_main_row][block.column] = list(OTHER_BYPASS)
        graph.bypass_state = bstate

        # Build a col→row lookup so expression pedal and stomp wiring can find
        # which row a block lives on (pre-effects on _pre_row, rest on _main_row).
        col_to_row = {b.column: _pre_row for b in pre_blocks}
        col_to_row.update({b.column: _main_row for b in main_blocks})
        all_blocks_flat = pre_blocks + main_blocks

        # --- Step 7: Wire expression pedal into target block ---
        ep = spec.expression_pedal
        if ep is not None:
            target_col = _slot_to_column(ep.block_slot, amp_col, cab_col)
            target_block = next((b for b in all_blocks_flat if b.column == target_col), None)
            if target_block is not None:
                ep_param = ParamGraph(
                    index=ep.param_index,
                    expression=0,
                    expression_min=ep.min_val,
                    expression_max=ep.max_val,
                )
                target_block.params.append(ep_param)

        # --- Step 8: Build stomp assignments (use block's actual row) ---
        for sg in spec.stomp_groups:
            target_col = _slot_to_column(sg.block_slot, amp_col, cab_col)
            stomped_block = next((b for b in all_blocks_flat if b.column == target_col), None)
            if stomped_block is not None:
                graph.stomp_assignments.append(
                    StompAssignment(
                        stomp_index=sg.stomp_index,
                        row=col_to_row.get(stomped_block.column, 0),
                        column=stomped_block.column,
                    )
                )

        return graph

    def validate_structure(self, spec: ToneSpec, catalog=None) -> list[str]:
        """Validate a ToneSpec structure per D-13 and return a list of violations.

        Rules enforced (D-13):
            1. amp_hash must be set (not 0 or None)
            2. cab_hash must be set (not 0 or None)
            3. No two effects may share the same .category

        Does NOT short-circuit — all violations are collected and returned.

        Args:
            spec: ToneSpec to validate.

        Returns:
            List of violation strings. Empty list means the spec is valid.
        """
        violations = []

        # Rule 1: amp_hash must be set (D-13)
        if spec.amp_hash in (0, None):
            violations.append(
                "ToneSpec missing amp block (amp_hash must be set)"
            )

        # Rule 2: cab_hash must be set (D-13)
        if spec.cab_hash in (0, None):
            violations.append(
                "ToneSpec missing cab block (cab_hash must be set)"
            )

        # Rule 3: no duplicate effect categories (D-13, T-03-10)
        category_counts = collections.Counter(e.category for e in spec.effects)
        for cat, count in category_counts.items():
            if count > 1:
                violations.append(
                    f"Duplicate effect category '{cat}' appears {count} times "
                    f"(D-13 forbids duplicates)"
                )

        # Rule 4: scene_config must have exactly 8 entries (AIGEN-04)
        if len(spec.scene_config) != 8:
            violations.append(
                f"scene_config must have exactly 8 scenes, got {len(spec.scene_config)}"
            )

        # Rule 5: amp/cab hash validation against catalog (when catalog provided)
        # NOTE: effect hashes are NOT checked here — effects use category-based resolution
        # in _resolve_effect_hashes() during assemble(). Checking them here would always
        # fail because block_hash=0 is the LLM-time default before resolution.
        if catalog is not None:
            for hash_val, label in [(spec.amp_hash, "amp_hash"), (spec.cab_hash, "cab_hash")]:
                try:
                    catalog.lookup_by_hash(hash_val)
                except Exception:
                    violations.append(
                        f"{label} 0x{hash_val:08X} not found in catalog — use a hash from the catalog"
                    )

        return violations


def _slot_to_column(block_slot, amp_col: int = 0, cab_col: int = 1) -> int:
    """Convert a block_slot identifier to a numeric column.

    block_slot may be an integer column index (direct) or a string like
    "amp", "cab", or a stringified integer "2". This helper normalises all
    forms to an int column so expression pedal and stomp wiring can locate
    their target BlockGraph by column.

    Args:
        block_slot: int column, or str "amp"/"cab"/"N".
        amp_col: Actual column of the amp block (depends on pre-amp effect count).
        cab_col: Actual column of the cab block.

    Returns:
        int column index.
    """
    if isinstance(block_slot, int):
        return block_slot
    # Named slots resolve to actual amp/cab column (not hardcoded 0/1)
    if block_slot == "amp":
        return amp_col
    if block_slot == "cab":
        return cab_col
    # Stringified integer
    try:
        return int(block_slot)
    except (ValueError, TypeError):
        return -1  # No match — target_block will be None
