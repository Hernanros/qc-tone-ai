from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class BinaryPreset(_message.Message):
    __slots__ = ("chains", "tags", "legacy_stomp_mode_stomp_data", "scene_tempo", "scene_labels", "midi_messages", "midi_messages_general", "bypass", "tempoProgramData", "layout_code_1", "layout_code_2", "created_version", "modified_version", "oldest_compatible_version", "cloud_id", "description", "stomp_mode_assignments", "model_update_notifications", "recompile_code_1", "recompile_code_2", "scene_colors", "stomp_labels", "midi_messages_general_v2", "single_stomp_labels", "stomp_is_momentary", "name", "hash", "date", "volume", "pan", "default_scene", "author_name", "author_id", "tempo", "side_chain_follow_exists", "zsk_7182_applied")
    class StompLabelsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: int
        value: str
        def __init__(self, key: _Optional[int] = ..., value: _Optional[str] = ...) -> None: ...
    class SingleStompLabelsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: int
        value: str
        def __init__(self, key: _Optional[int] = ..., value: _Optional[str] = ...) -> None: ...
    class StompIsMomentaryEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: int
        value: bool
        def __init__(self, key: _Optional[int] = ..., value: _Optional[bool] = ...) -> None: ...
    CHAINS_FIELD_NUMBER: _ClassVar[int]
    TAGS_FIELD_NUMBER: _ClassVar[int]
    LEGACY_STOMP_MODE_STOMP_DATA_FIELD_NUMBER: _ClassVar[int]
    SCENE_TEMPO_FIELD_NUMBER: _ClassVar[int]
    SCENE_LABELS_FIELD_NUMBER: _ClassVar[int]
    MIDI_MESSAGES_FIELD_NUMBER: _ClassVar[int]
    MIDI_MESSAGES_GENERAL_FIELD_NUMBER: _ClassVar[int]
    BYPASS_FIELD_NUMBER: _ClassVar[int]
    TEMPOPROGRAMDATA_FIELD_NUMBER: _ClassVar[int]
    LAYOUT_CODE_1_FIELD_NUMBER: _ClassVar[int]
    LAYOUT_CODE_2_FIELD_NUMBER: _ClassVar[int]
    CREATED_VERSION_FIELD_NUMBER: _ClassVar[int]
    MODIFIED_VERSION_FIELD_NUMBER: _ClassVar[int]
    OLDEST_COMPATIBLE_VERSION_FIELD_NUMBER: _ClassVar[int]
    CLOUD_ID_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    STOMP_MODE_ASSIGNMENTS_FIELD_NUMBER: _ClassVar[int]
    MODEL_UPDATE_NOTIFICATIONS_FIELD_NUMBER: _ClassVar[int]
    RECOMPILE_CODE_1_FIELD_NUMBER: _ClassVar[int]
    RECOMPILE_CODE_2_FIELD_NUMBER: _ClassVar[int]
    SCENE_COLORS_FIELD_NUMBER: _ClassVar[int]
    STOMP_LABELS_FIELD_NUMBER: _ClassVar[int]
    MIDI_MESSAGES_GENERAL_V2_FIELD_NUMBER: _ClassVar[int]
    SINGLE_STOMP_LABELS_FIELD_NUMBER: _ClassVar[int]
    STOMP_IS_MOMENTARY_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    HASH_FIELD_NUMBER: _ClassVar[int]
    DATE_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    PAN_FIELD_NUMBER: _ClassVar[int]
    DEFAULT_SCENE_FIELD_NUMBER: _ClassVar[int]
    AUTHOR_NAME_FIELD_NUMBER: _ClassVar[int]
    AUTHOR_ID_FIELD_NUMBER: _ClassVar[int]
    TEMPO_FIELD_NUMBER: _ClassVar[int]
    SIDE_CHAIN_FOLLOW_EXISTS_FIELD_NUMBER: _ClassVar[int]
    ZSK_7182_APPLIED_FIELD_NUMBER: _ClassVar[int]
    chains: _containers.RepeatedCompositeFieldContainer[Chain]
    tags: _containers.RepeatedScalarFieldContainer[str]
    legacy_stomp_mode_stomp_data: _containers.RepeatedCompositeFieldContainer[LegacyStompModeStompData]
    scene_tempo: _containers.RepeatedScalarFieldContainer[int]
    scene_labels: _containers.RepeatedScalarFieldContainer[str]
    midi_messages: _containers.RepeatedCompositeFieldContainer[MidiMessageInfo]
    midi_messages_general: _containers.RepeatedCompositeFieldContainer[MidiMessageInfo]
    bypass: _containers.RepeatedCompositeFieldContainer[Bypass]
    tempoProgramData: _containers.RepeatedCompositeFieldContainer[Model]
    layout_code_1: _containers.RepeatedScalarFieldContainer[int]
    layout_code_2: _containers.RepeatedScalarFieldContainer[int]
    created_version: _containers.RepeatedScalarFieldContainer[str]
    modified_version: _containers.RepeatedScalarFieldContainer[str]
    oldest_compatible_version: _containers.RepeatedScalarFieldContainer[str]
    cloud_id: _containers.RepeatedScalarFieldContainer[str]
    description: _containers.RepeatedScalarFieldContainer[str]
    stomp_mode_assignments: _containers.RepeatedCompositeFieldContainer[StompModeAssignment]
    model_update_notifications: _containers.RepeatedCompositeFieldContainer[SlotNotification]
    recompile_code_1: _containers.RepeatedScalarFieldContainer[int]
    recompile_code_2: _containers.RepeatedScalarFieldContainer[int]
    scene_colors: _containers.RepeatedScalarFieldContainer[int]
    stomp_labels: _containers.ScalarMap[int, str]
    midi_messages_general_v2: _containers.RepeatedCompositeFieldContainer[MidiMessageInfo]
    single_stomp_labels: _containers.ScalarMap[int, str]
    stomp_is_momentary: _containers.ScalarMap[int, bool]
    name: str
    hash: int
    date: str
    volume: float
    pan: float
    default_scene: int
    author_name: str
    author_id: str
    tempo: int
    side_chain_follow_exists: bool
    zsk_7182_applied: bool
    def __init__(self, chains: _Optional[_Iterable[_Union[Chain, _Mapping]]] = ..., tags: _Optional[_Iterable[str]] = ..., legacy_stomp_mode_stomp_data: _Optional[_Iterable[_Union[LegacyStompModeStompData, _Mapping]]] = ..., scene_tempo: _Optional[_Iterable[int]] = ..., scene_labels: _Optional[_Iterable[str]] = ..., midi_messages: _Optional[_Iterable[_Union[MidiMessageInfo, _Mapping]]] = ..., midi_messages_general: _Optional[_Iterable[_Union[MidiMessageInfo, _Mapping]]] = ..., bypass: _Optional[_Iterable[_Union[Bypass, _Mapping]]] = ..., tempoProgramData: _Optional[_Iterable[_Union[Model, _Mapping]]] = ..., layout_code_1: _Optional[_Iterable[int]] = ..., layout_code_2: _Optional[_Iterable[int]] = ..., created_version: _Optional[_Iterable[str]] = ..., modified_version: _Optional[_Iterable[str]] = ..., oldest_compatible_version: _Optional[_Iterable[str]] = ..., cloud_id: _Optional[_Iterable[str]] = ..., description: _Optional[_Iterable[str]] = ..., stomp_mode_assignments: _Optional[_Iterable[_Union[StompModeAssignment, _Mapping]]] = ..., model_update_notifications: _Optional[_Iterable[_Union[SlotNotification, _Mapping]]] = ..., recompile_code_1: _Optional[_Iterable[int]] = ..., recompile_code_2: _Optional[_Iterable[int]] = ..., scene_colors: _Optional[_Iterable[int]] = ..., stomp_labels: _Optional[_Mapping[int, str]] = ..., midi_messages_general_v2: _Optional[_Iterable[_Union[MidiMessageInfo, _Mapping]]] = ..., single_stomp_labels: _Optional[_Mapping[int, str]] = ..., stomp_is_momentary: _Optional[_Mapping[int, bool]] = ..., name: _Optional[str] = ..., hash: _Optional[int] = ..., date: _Optional[str] = ..., volume: _Optional[float] = ..., pan: _Optional[float] = ..., default_scene: _Optional[int] = ..., author_name: _Optional[str] = ..., author_id: _Optional[str] = ..., tempo: _Optional[int] = ..., side_chain_follow_exists: _Optional[bool] = ..., zsk_7182_applied: _Optional[bool] = ...) -> None: ...

class Chain(_message.Message):
    __slots__ = ("models", "split_control_points", "splitter", "mixer", "output_control", "splitBypass", "mixBypass", "combined_splitter", "input_control", "in_portid", "out_portid", "row")
    MODELS_FIELD_NUMBER: _ClassVar[int]
    SPLIT_CONTROL_POINTS_FIELD_NUMBER: _ClassVar[int]
    SPLITTER_FIELD_NUMBER: _ClassVar[int]
    MIXER_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_CONTROL_FIELD_NUMBER: _ClassVar[int]
    SPLITBYPASS_FIELD_NUMBER: _ClassVar[int]
    MIXBYPASS_FIELD_NUMBER: _ClassVar[int]
    COMBINED_SPLITTER_FIELD_NUMBER: _ClassVar[int]
    INPUT_CONTROL_FIELD_NUMBER: _ClassVar[int]
    IN_PORTID_FIELD_NUMBER: _ClassVar[int]
    OUT_PORTID_FIELD_NUMBER: _ClassVar[int]
    ROW_FIELD_NUMBER: _ClassVar[int]
    models: _containers.RepeatedCompositeFieldContainer[Model]
    split_control_points: _containers.RepeatedCompositeFieldContainer[SplitControlPoints]
    splitter: _containers.RepeatedCompositeFieldContainer[Model]
    mixer: _containers.RepeatedCompositeFieldContainer[Model]
    output_control: _containers.RepeatedCompositeFieldContainer[Model]
    splitBypass: _containers.RepeatedCompositeFieldContainer[SceneBypass]
    mixBypass: _containers.RepeatedCompositeFieldContainer[SceneBypass]
    combined_splitter: _containers.RepeatedCompositeFieldContainer[Model]
    input_control: _containers.RepeatedCompositeFieldContainer[Model]
    in_portid: int
    out_portid: int
    row: int
    def __init__(self, models: _Optional[_Iterable[_Union[Model, _Mapping]]] = ..., split_control_points: _Optional[_Iterable[_Union[SplitControlPoints, _Mapping]]] = ..., splitter: _Optional[_Iterable[_Union[Model, _Mapping]]] = ..., mixer: _Optional[_Iterable[_Union[Model, _Mapping]]] = ..., output_control: _Optional[_Iterable[_Union[Model, _Mapping]]] = ..., splitBypass: _Optional[_Iterable[_Union[SceneBypass, _Mapping]]] = ..., mixBypass: _Optional[_Iterable[_Union[SceneBypass, _Mapping]]] = ..., combined_splitter: _Optional[_Iterable[_Union[Model, _Mapping]]] = ..., input_control: _Optional[_Iterable[_Union[Model, _Mapping]]] = ..., in_portid: _Optional[int] = ..., out_portid: _Optional[int] = ..., row: _Optional[int] = ...) -> None: ...

class Model(_message.Message):
    __slots__ = ("params", "bypass_expression", "expression_bypass_info", "hash", "column", "notify_flag", "sidechain_sink_flag", "sidechain_source_flag")
    PARAMS_FIELD_NUMBER: _ClassVar[int]
    BYPASS_EXPRESSION_FIELD_NUMBER: _ClassVar[int]
    EXPRESSION_BYPASS_INFO_FIELD_NUMBER: _ClassVar[int]
    HASH_FIELD_NUMBER: _ClassVar[int]
    COLUMN_FIELD_NUMBER: _ClassVar[int]
    NOTIFY_FLAG_FIELD_NUMBER: _ClassVar[int]
    SIDECHAIN_SINK_FLAG_FIELD_NUMBER: _ClassVar[int]
    SIDECHAIN_SOURCE_FLAG_FIELD_NUMBER: _ClassVar[int]
    params: _containers.RepeatedCompositeFieldContainer[Param]
    bypass_expression: _containers.RepeatedCompositeFieldContainer[Expression]
    expression_bypass_info: _containers.RepeatedCompositeFieldContainer[ExpressionBypassInfo]
    hash: int
    column: int
    notify_flag: bool
    sidechain_sink_flag: bool
    sidechain_source_flag: bool
    def __init__(self, params: _Optional[_Iterable[_Union[Param, _Mapping]]] = ..., bypass_expression: _Optional[_Iterable[_Union[Expression, _Mapping]]] = ..., expression_bypass_info: _Optional[_Iterable[_Union[ExpressionBypassInfo, _Mapping]]] = ..., hash: _Optional[int] = ..., column: _Optional[int] = ..., notify_flag: _Optional[bool] = ..., sidechain_sink_flag: _Optional[bool] = ..., sidechain_source_flag: _Optional[bool] = ...) -> None: ...

class SplitControlPoints(_message.Message):
    __slots__ = ("split", "mix")
    SPLIT_FIELD_NUMBER: _ClassVar[int]
    MIX_FIELD_NUMBER: _ClassVar[int]
    split: int
    mix: int
    def __init__(self, split: _Optional[int] = ..., mix: _Optional[int] = ...) -> None: ...

class Bypass(_message.Message):
    __slots__ = ("colBypass", "row")
    COLBYPASS_FIELD_NUMBER: _ClassVar[int]
    ROW_FIELD_NUMBER: _ClassVar[int]
    colBypass: _containers.RepeatedCompositeFieldContainer[ColBypass]
    row: int
    def __init__(self, colBypass: _Optional[_Iterable[_Union[ColBypass, _Mapping]]] = ..., row: _Optional[int] = ...) -> None: ...

class ColBypass(_message.Message):
    __slots__ = ("sceneBypass", "column", "sceneMode")
    SCENEBYPASS_FIELD_NUMBER: _ClassVar[int]
    COLUMN_FIELD_NUMBER: _ClassVar[int]
    SCENEMODE_FIELD_NUMBER: _ClassVar[int]
    sceneBypass: _containers.RepeatedCompositeFieldContainer[SceneBypass]
    column: int
    sceneMode: bool
    def __init__(self, sceneBypass: _Optional[_Iterable[_Union[SceneBypass, _Mapping]]] = ..., column: _Optional[int] = ..., sceneMode: _Optional[bool] = ...) -> None: ...

class SceneBypass(_message.Message):
    __slots__ = ("bypass",)
    BYPASS_FIELD_NUMBER: _ClassVar[int]
    bypass: bool
    def __init__(self, bypass: _Optional[bool] = ...) -> None: ...

class Param(_message.Message):
    __slots__ = ("param_values", "dynamic_steps", "dynamic_icons", "dynamic_metadata", "expression", "expression_min", "expression_max", "scene_mode", "index", "is_led")
    PARAM_VALUES_FIELD_NUMBER: _ClassVar[int]
    DYNAMIC_STEPS_FIELD_NUMBER: _ClassVar[int]
    DYNAMIC_ICONS_FIELD_NUMBER: _ClassVar[int]
    DYNAMIC_METADATA_FIELD_NUMBER: _ClassVar[int]
    EXPRESSION_FIELD_NUMBER: _ClassVar[int]
    EXPRESSION_MIN_FIELD_NUMBER: _ClassVar[int]
    EXPRESSION_MAX_FIELD_NUMBER: _ClassVar[int]
    SCENE_MODE_FIELD_NUMBER: _ClassVar[int]
    INDEX_FIELD_NUMBER: _ClassVar[int]
    IS_LED_FIELD_NUMBER: _ClassVar[int]
    param_values: _containers.RepeatedCompositeFieldContainer[ParamValue]
    dynamic_steps: _containers.RepeatedScalarFieldContainer[str]
    dynamic_icons: _containers.RepeatedScalarFieldContainer[str]
    dynamic_metadata: _containers.RepeatedScalarFieldContainer[str]
    expression: int
    expression_min: float
    expression_max: float
    scene_mode: bool
    index: int
    is_led: bool
    def __init__(self, param_values: _Optional[_Iterable[_Union[ParamValue, _Mapping]]] = ..., dynamic_steps: _Optional[_Iterable[str]] = ..., dynamic_icons: _Optional[_Iterable[str]] = ..., dynamic_metadata: _Optional[_Iterable[str]] = ..., expression: _Optional[int] = ..., expression_min: _Optional[float] = ..., expression_max: _Optional[float] = ..., scene_mode: _Optional[bool] = ..., index: _Optional[int] = ..., is_led: _Optional[bool] = ...) -> None: ...

class ParamValue(_message.Message):
    __slots__ = ("int_value", "float_value", "string_value")
    INT_VALUE_FIELD_NUMBER: _ClassVar[int]
    FLOAT_VALUE_FIELD_NUMBER: _ClassVar[int]
    STRING_VALUE_FIELD_NUMBER: _ClassVar[int]
    int_value: int
    float_value: float
    string_value: str
    def __init__(self, int_value: _Optional[int] = ..., float_value: _Optional[float] = ..., string_value: _Optional[str] = ...) -> None: ...

class LegacyStompModeStompData(_message.Message):
    __slots__ = ("row", "column")
    ROW_FIELD_NUMBER: _ClassVar[int]
    COLUMN_FIELD_NUMBER: _ClassVar[int]
    row: int
    column: int
    def __init__(self, row: _Optional[int] = ..., column: _Optional[int] = ...) -> None: ...

class StompModeAssignment(_message.Message):
    __slots__ = ("row", "column", "stomp_index")
    ROW_FIELD_NUMBER: _ClassVar[int]
    COLUMN_FIELD_NUMBER: _ClassVar[int]
    STOMP_INDEX_FIELD_NUMBER: _ClassVar[int]
    row: int
    column: int
    stomp_index: int
    def __init__(self, row: _Optional[int] = ..., column: _Optional[int] = ..., stomp_index: _Optional[int] = ...) -> None: ...

class MidiMessageInfo(_message.Message):
    __slots__ = ("type", "channel", "param1", "param2", "param3")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    CHANNEL_FIELD_NUMBER: _ClassVar[int]
    PARAM1_FIELD_NUMBER: _ClassVar[int]
    PARAM2_FIELD_NUMBER: _ClassVar[int]
    PARAM3_FIELD_NUMBER: _ClassVar[int]
    type: int
    channel: int
    param1: int
    param2: int
    param3: int
    def __init__(self, type: _Optional[int] = ..., channel: _Optional[int] = ..., param1: _Optional[int] = ..., param2: _Optional[int] = ..., param3: _Optional[int] = ...) -> None: ...

class Expression(_message.Message):
    __slots__ = ("expression", "expression_min", "expression_max")
    EXPRESSION_FIELD_NUMBER: _ClassVar[int]
    EXPRESSION_MIN_FIELD_NUMBER: _ClassVar[int]
    EXPRESSION_MAX_FIELD_NUMBER: _ClassVar[int]
    expression: int
    expression_min: float
    expression_max: float
    def __init__(self, expression: _Optional[int] = ..., expression_min: _Optional[float] = ..., expression_max: _Optional[float] = ...) -> None: ...

class ExpressionBypassInfo(_message.Message):
    __slots__ = ("type", "invert", "delay_ms", "latch_emulation")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    INVERT_FIELD_NUMBER: _ClassVar[int]
    DELAY_MS_FIELD_NUMBER: _ClassVar[int]
    LATCH_EMULATION_FIELD_NUMBER: _ClassVar[int]
    type: int
    invert: bool
    delay_ms: int
    latch_emulation: bool
    def __init__(self, type: _Optional[int] = ..., invert: _Optional[bool] = ..., delay_ms: _Optional[int] = ..., latch_emulation: _Optional[bool] = ...) -> None: ...

class SlotNotification(_message.Message):
    __slots__ = ("row", "column")
    ROW_FIELD_NUMBER: _ClassVar[int]
    COLUMN_FIELD_NUMBER: _ClassVar[int]
    row: int
    column: int
    def __init__(self, row: _Optional[int] = ..., column: _Optional[int] = ...) -> None: ...
