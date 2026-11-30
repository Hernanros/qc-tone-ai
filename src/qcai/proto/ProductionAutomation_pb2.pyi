import Preset_pb2 as _Preset_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class CortexMessageType(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        Undefined: _ClassVar[CortexMessageType.Enum]
        Grid: _ClassVar[CortexMessageType.Enum]
        SetlistPosition: _ClassVar[CortexMessageType.Enum]
        IOSettings: _ClassVar[CortexMessageType.Enum]
        File: _ClassVar[CortexMessageType.Enum]
        IOMeter: _ClassVar[CortexMessageType.Enum]
        Tuner: _ClassVar[CortexMessageType.Enum]
        Diagnostics: _ClassVar[CortexMessageType.Enum]
        MIDISettings: _ClassVar[CortexMessageType.Enum]
        GeneralSettings: _ClassVar[CortexMessageType.Enum]
        Version: _ClassVar[CortexMessageType.Enum]
        ProductionAutomationMode: _ClassVar[CortexMessageType.Enum]
        GridMove: _ClassVar[CortexMessageType.Enum]
        Scene: _ClassVar[CortexMessageType.Enum]
        Mode: _ClassVar[CortexMessageType.Enum]
        RecallPreset: _ClassVar[CortexMessageType.Enum]
        EnableCaptureOut: _ClassVar[CortexMessageType.Enum]
        MasterVolume: _ClassVar[CortexMessageType.Enum]
        CloudLogin: _ClassVar[CortexMessageType.Enum]
        DefaultParameters: _ClassVar[CortexMessageType.Enum]
        RecentsFavorites: _ClassVar[CortexMessageType.Enum]
        UndoRedo: _ClassVar[CortexMessageType.Enum]
        SceneCopy: _ClassVar[CortexMessageType.Enum]
        SceneLabel: _ClassVar[CortexMessageType.Enum]
        ShowGigView: _ClassVar[CortexMessageType.Enum]
        Screenshot: _ClassVar[CortexMessageType.Enum]
        CPULoad: _ClassVar[CortexMessageType.Enum]
        ShowTuner: _ClassVar[CortexMessageType.Enum]
        Looper: _ClassVar[CortexMessageType.Enum]
        ProductForward: _ClassVar[CortexMessageType.Enum]
        BackupsForward: _ClassVar[CortexMessageType.Enum]
        LogsForward: _ClassVar[CortexMessageType.Enum]
        KeepAlive: _ClassVar[CortexMessageType.Enum]
        GlobalTempo: _ClassVar[CortexMessageType.Enum]
        PresetDirty: _ClassVar[CortexMessageType.Enum]
        ModuleStats: _ClassVar[CortexMessageType.Enum]
        NeuralCapture: _ClassVar[CortexMessageType.Enum]
        GridModelMeter: _ClassVar[CortexMessageType.Enum]
        GlobalEQ: _ClassVar[CortexMessageType.Enum]
        RecentSearches: _ClassVar[CortexMessageType.Enum]
        LocalBackup: _ClassVar[CortexMessageType.Enum]
        CloudBackup: _ClassVar[CortexMessageType.Enum]
        CompilerInhibitedModules: _ClassVar[CortexMessageType.Enum]
        SystemTimeSync: _ClassVar[CortexMessageType.Enum]
        Logs: _ClassVar[CortexMessageType.Enum]
        ProcessDownloadsQueue: _ClassVar[CortexMessageType.Enum]
        CloudProduct: _ClassVar[CortexMessageType.Enum]
        Confirmation: _ClassVar[CortexMessageType.Enum]
        SceneColor: _ClassVar[CortexMessageType.Enum]
        Connection: _ClassVar[CortexMessageType.Enum]
        NewModels: _ClassVar[CortexMessageType.Enum]
        ModelRepo: _ClassVar[CortexMessageType.Enum]
        ResetCommsBuffers: _ClassVar[CortexMessageType.Enum]
        SuspendConnection: _ClassVar[CortexMessageType.Enum]
        PinnedModels: _ClassVar[CortexMessageType.Enum]
        GigViewButton: _ClassVar[CortexMessageType.Enum]
        GenericError: _ClassVar[CortexMessageType.Enum]
        BulkOperation: _ClassVar[CortexMessageType.Enum]
        License: _ClassVar[CortexMessageType.Enum]
        PresetSpeedTest: _ClassVar[CortexMessageType.Enum]
        Updater: _ClassVar[CortexMessageType.Enum]
        UpdaterForward: _ClassVar[CortexMessageType.Enum]
        GainCalibration: _ClassVar[CortexMessageType.Enum]
        NeuralCapture2: _ClassVar[CortexMessageType.Enum]
        Serialization: _ClassVar[CortexMessageType.Enum]
        TestFarm: _ClassVar[CortexMessageType.Enum]
        ProductionTest: _ClassVar[CortexMessageType.Enum]
        LoadAutomatedTestPreset: _ClassVar[CortexMessageType.Enum]
        SetTestPresetInputOutputPorts: _ClassVar[CortexMessageType.Enum]
        SetTestPresetSplitMixPoints: _ClassVar[CortexMessageType.Enum]
        GenerateTestPreset: _ClassVar[CortexMessageType.Enum]
        NumberOfMessageTypes: _ClassVar[CortexMessageType.Enum]
    Undefined: CortexMessageType.Enum
    Grid: CortexMessageType.Enum
    SetlistPosition: CortexMessageType.Enum
    IOSettings: CortexMessageType.Enum
    File: CortexMessageType.Enum
    IOMeter: CortexMessageType.Enum
    Tuner: CortexMessageType.Enum
    Diagnostics: CortexMessageType.Enum
    MIDISettings: CortexMessageType.Enum
    GeneralSettings: CortexMessageType.Enum
    Version: CortexMessageType.Enum
    ProductionAutomationMode: CortexMessageType.Enum
    GridMove: CortexMessageType.Enum
    Scene: CortexMessageType.Enum
    Mode: CortexMessageType.Enum
    RecallPreset: CortexMessageType.Enum
    EnableCaptureOut: CortexMessageType.Enum
    MasterVolume: CortexMessageType.Enum
    CloudLogin: CortexMessageType.Enum
    DefaultParameters: CortexMessageType.Enum
    RecentsFavorites: CortexMessageType.Enum
    UndoRedo: CortexMessageType.Enum
    SceneCopy: CortexMessageType.Enum
    SceneLabel: CortexMessageType.Enum
    ShowGigView: CortexMessageType.Enum
    Screenshot: CortexMessageType.Enum
    CPULoad: CortexMessageType.Enum
    ShowTuner: CortexMessageType.Enum
    Looper: CortexMessageType.Enum
    ProductForward: CortexMessageType.Enum
    BackupsForward: CortexMessageType.Enum
    LogsForward: CortexMessageType.Enum
    KeepAlive: CortexMessageType.Enum
    GlobalTempo: CortexMessageType.Enum
    PresetDirty: CortexMessageType.Enum
    ModuleStats: CortexMessageType.Enum
    NeuralCapture: CortexMessageType.Enum
    GridModelMeter: CortexMessageType.Enum
    GlobalEQ: CortexMessageType.Enum
    RecentSearches: CortexMessageType.Enum
    LocalBackup: CortexMessageType.Enum
    CloudBackup: CortexMessageType.Enum
    CompilerInhibitedModules: CortexMessageType.Enum
    SystemTimeSync: CortexMessageType.Enum
    Logs: CortexMessageType.Enum
    ProcessDownloadsQueue: CortexMessageType.Enum
    CloudProduct: CortexMessageType.Enum
    Confirmation: CortexMessageType.Enum
    SceneColor: CortexMessageType.Enum
    Connection: CortexMessageType.Enum
    NewModels: CortexMessageType.Enum
    ModelRepo: CortexMessageType.Enum
    ResetCommsBuffers: CortexMessageType.Enum
    SuspendConnection: CortexMessageType.Enum
    PinnedModels: CortexMessageType.Enum
    GigViewButton: CortexMessageType.Enum
    GenericError: CortexMessageType.Enum
    BulkOperation: CortexMessageType.Enum
    License: CortexMessageType.Enum
    PresetSpeedTest: CortexMessageType.Enum
    Updater: CortexMessageType.Enum
    UpdaterForward: CortexMessageType.Enum
    GainCalibration: CortexMessageType.Enum
    NeuralCapture2: CortexMessageType.Enum
    Serialization: CortexMessageType.Enum
    TestFarm: CortexMessageType.Enum
    ProductionTest: CortexMessageType.Enum
    LoadAutomatedTestPreset: CortexMessageType.Enum
    SetTestPresetInputOutputPorts: CortexMessageType.Enum
    SetTestPresetSplitMixPoints: CortexMessageType.Enum
    GenerateTestPreset: CortexMessageType.Enum
    NumberOfMessageTypes: CortexMessageType.Enum
    def __init__(self) -> None: ...

class MessageAction(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        CREATE: _ClassVar[MessageAction.Enum]
        UPDATE: _ClassVar[MessageAction.Enum]
        DELETE: _ClassVar[MessageAction.Enum]
        READ: _ClassVar[MessageAction.Enum]
        MOVE: _ClassVar[MessageAction.Enum]
        COPY: _ClassVar[MessageAction.Enum]
        UPLOAD: _ClassVar[MessageAction.Enum]
        DOWNLOAD: _ClassVar[MessageAction.Enum]
        SWAP: _ClassVar[MessageAction.Enum]
    CREATE: MessageAction.Enum
    UPDATE: MessageAction.Enum
    DELETE: MessageAction.Enum
    READ: MessageAction.Enum
    MOVE: MessageAction.Enum
    COPY: MessageAction.Enum
    UPLOAD: MessageAction.Enum
    DOWNLOAD: MessageAction.Enum
    SWAP: MessageAction.Enum
    def __init__(self) -> None: ...

class HTTPOperation(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        GET: _ClassVar[HTTPOperation.Enum]
        PUT: _ClassVar[HTTPOperation.Enum]
        POST: _ClassVar[HTTPOperation.Enum]
        DELETE: _ClassVar[HTTPOperation.Enum]
    GET: HTTPOperation.Enum
    PUT: HTTPOperation.Enum
    POST: HTTPOperation.Enum
    DELETE: HTTPOperation.Enum
    def __init__(self) -> None: ...

class LooperUpdateType(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        METER: _ClassVar[LooperUpdateType.Enum]
        BUTTONS: _ClassVar[LooperUpdateType.Enum]
    METER: LooperUpdateType.Enum
    BUTTONS: LooperUpdateType.Enum
    def __init__(self) -> None: ...

class RecallPresetReason(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        OTHER: _ClassVar[RecallPresetReason.Enum]
        UNDO: _ClassVar[RecallPresetReason.Enum]
        SAVE: _ClassVar[RecallPresetReason.Enum]
    OTHER: RecallPresetReason.Enum
    UNDO: RecallPresetReason.Enum
    SAVE: RecallPresetReason.Enum
    def __init__(self) -> None: ...

class VersionMessage(_message.Message):
    __slots__ = ("action", "request_id", "linux_kernel_version", "zenos_git_hash", "zenwireless_fw_version", "uboot_version", "app_fw_version", "bootloader_fw_version", "device_serial_number", "comms_version", "device_type", "is_ess", "custom_name", "mac_address", "zencoder_fw_app", "zencoder_fw_bootloader", "cortex_control_version", "cortex_control_version_valid")
    class DeviceType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        QC: _ClassVar[VersionMessage.DeviceType]
        ATMA: _ClassVar[VersionMessage.DeviceType]
    QC: VersionMessage.DeviceType
    ATMA: VersionMessage.DeviceType
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    LINUX_KERNEL_VERSION_FIELD_NUMBER: _ClassVar[int]
    ZENOS_GIT_HASH_FIELD_NUMBER: _ClassVar[int]
    ZENWIRELESS_FW_VERSION_FIELD_NUMBER: _ClassVar[int]
    UBOOT_VERSION_FIELD_NUMBER: _ClassVar[int]
    APP_FW_VERSION_FIELD_NUMBER: _ClassVar[int]
    BOOTLOADER_FW_VERSION_FIELD_NUMBER: _ClassVar[int]
    DEVICE_SERIAL_NUMBER_FIELD_NUMBER: _ClassVar[int]
    COMMS_VERSION_FIELD_NUMBER: _ClassVar[int]
    DEVICE_TYPE_FIELD_NUMBER: _ClassVar[int]
    IS_ESS_FIELD_NUMBER: _ClassVar[int]
    CUSTOM_NAME_FIELD_NUMBER: _ClassVar[int]
    MAC_ADDRESS_FIELD_NUMBER: _ClassVar[int]
    ZENCODER_FW_APP_FIELD_NUMBER: _ClassVar[int]
    ZENCODER_FW_BOOTLOADER_FIELD_NUMBER: _ClassVar[int]
    CORTEX_CONTROL_VERSION_FIELD_NUMBER: _ClassVar[int]
    CORTEX_CONTROL_VERSION_VALID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    linux_kernel_version: str
    zenos_git_hash: str
    zenwireless_fw_version: str
    uboot_version: str
    app_fw_version: str
    bootloader_fw_version: str
    device_serial_number: str
    comms_version: bytes
    device_type: VersionMessage.DeviceType
    is_ess: bool
    custom_name: str
    mac_address: str
    zencoder_fw_app: str
    zencoder_fw_bootloader: str
    cortex_control_version: str
    cortex_control_version_valid: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., linux_kernel_version: _Optional[str] = ..., zenos_git_hash: _Optional[str] = ..., zenwireless_fw_version: _Optional[str] = ..., uboot_version: _Optional[str] = ..., app_fw_version: _Optional[str] = ..., bootloader_fw_version: _Optional[str] = ..., device_serial_number: _Optional[str] = ..., comms_version: _Optional[bytes] = ..., device_type: _Optional[_Union[VersionMessage.DeviceType, str]] = ..., is_ess: _Optional[bool] = ..., custom_name: _Optional[str] = ..., mac_address: _Optional[str] = ..., zencoder_fw_app: _Optional[str] = ..., zencoder_fw_bootloader: _Optional[str] = ..., cortex_control_version: _Optional[str] = ..., cortex_control_version_valid: _Optional[bool] = ...) -> None: ...

class HeadphonesFeedLevel(_message.Message):
    __slots__ = ("level", "output_port_id")
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_PORT_ID_FIELD_NUMBER: _ClassVar[int]
    level: float
    output_port_id: int
    def __init__(self, level: _Optional[float] = ..., output_port_id: _Optional[int] = ...) -> None: ...

class InputPortSettings(_message.Message):
    __slots__ = ("input_port_id", "level", "input_zmode", "input_type", "ground_lift", "plugged")
    INPUT_PORT_ID_FIELD_NUMBER: _ClassVar[int]
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    INPUT_ZMODE_FIELD_NUMBER: _ClassVar[int]
    INPUT_TYPE_FIELD_NUMBER: _ClassVar[int]
    GROUND_LIFT_FIELD_NUMBER: _ClassVar[int]
    PLUGGED_FIELD_NUMBER: _ClassVar[int]
    input_port_id: int
    level: float
    input_zmode: float
    input_type: float
    ground_lift: float
    plugged: bool
    def __init__(self, input_port_id: _Optional[int] = ..., level: _Optional[float] = ..., input_zmode: _Optional[float] = ..., input_type: _Optional[float] = ..., ground_lift: _Optional[float] = ..., plugged: _Optional[bool] = ...) -> None: ...

class OutputPortSettings(_message.Message):
    __slots__ = ("output_port_id", "level", "ground_lift", "mute", "plugged")
    OUTPUT_PORT_ID_FIELD_NUMBER: _ClassVar[int]
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    GROUND_LIFT_FIELD_NUMBER: _ClassVar[int]
    MUTE_FIELD_NUMBER: _ClassVar[int]
    PLUGGED_FIELD_NUMBER: _ClassVar[int]
    output_port_id: int
    level: float
    ground_lift: float
    mute: bool
    plugged: bool
    def __init__(self, output_port_id: _Optional[int] = ..., level: _Optional[float] = ..., ground_lift: _Optional[float] = ..., mute: _Optional[bool] = ..., plugged: _Optional[bool] = ...) -> None: ...

class HeadphonesSettings(_message.Message):
    __slots__ = ("hp_feed", "level", "plugged")
    HP_FEED_FIELD_NUMBER: _ClassVar[int]
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    PLUGGED_FIELD_NUMBER: _ClassVar[int]
    hp_feed: _containers.RepeatedCompositeFieldContainer[HeadphonesFeedLevel]
    level: float
    plugged: bool
    def __init__(self, hp_feed: _Optional[_Iterable[_Union[HeadphonesFeedLevel, _Mapping]]] = ..., level: _Optional[float] = ..., plugged: _Optional[bool] = ...) -> None: ...

class USBPortSettings(_message.Message):
    __slots__ = ("level", "hp_select", "plugged", "dry_wet")
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    HP_SELECT_FIELD_NUMBER: _ClassVar[int]
    PLUGGED_FIELD_NUMBER: _ClassVar[int]
    DRY_WET_FIELD_NUMBER: _ClassVar[int]
    level: float
    hp_select: float
    plugged: bool
    dry_wet: float
    def __init__(self, level: _Optional[float] = ..., hp_select: _Optional[float] = ..., plugged: _Optional[bool] = ..., dry_wet: _Optional[float] = ...) -> None: ...

class ExpPortSettings(_message.Message):
    __slots__ = ("exp_port_id", "plugged", "level", "calibrating")
    EXP_PORT_ID_FIELD_NUMBER: _ClassVar[int]
    PLUGGED_FIELD_NUMBER: _ClassVar[int]
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    CALIBRATING_FIELD_NUMBER: _ClassVar[int]
    exp_port_id: int
    plugged: bool
    level: float
    calibrating: bool
    def __init__(self, exp_port_id: _Optional[int] = ..., plugged: _Optional[bool] = ..., level: _Optional[float] = ..., calibrating: _Optional[bool] = ...) -> None: ...

class MIDIPortSettings(_message.Message):
    __slots__ = ("midi_thru",)
    MIDI_THRU_FIELD_NUMBER: _ClassVar[int]
    midi_thru: float
    def __init__(self, midi_thru: _Optional[float] = ...) -> None: ...

class PortSettings(_message.Message):
    __slots__ = ("in_port", "out_port", "exp_port", "hp_port", "usb_port", "midi_port")
    IN_PORT_FIELD_NUMBER: _ClassVar[int]
    OUT_PORT_FIELD_NUMBER: _ClassVar[int]
    EXP_PORT_FIELD_NUMBER: _ClassVar[int]
    HP_PORT_FIELD_NUMBER: _ClassVar[int]
    USB_PORT_FIELD_NUMBER: _ClassVar[int]
    MIDI_PORT_FIELD_NUMBER: _ClassVar[int]
    in_port: _containers.RepeatedCompositeFieldContainer[InputPortSettings]
    out_port: _containers.RepeatedCompositeFieldContainer[OutputPortSettings]
    exp_port: _containers.RepeatedCompositeFieldContainer[ExpPortSettings]
    hp_port: HeadphonesSettings
    usb_port: USBPortSettings
    midi_port: MIDIPortSettings
    def __init__(self, in_port: _Optional[_Iterable[_Union[InputPortSettings, _Mapping]]] = ..., out_port: _Optional[_Iterable[_Union[OutputPortSettings, _Mapping]]] = ..., exp_port: _Optional[_Iterable[_Union[ExpPortSettings, _Mapping]]] = ..., hp_port: _Optional[_Union[HeadphonesSettings, _Mapping]] = ..., usb_port: _Optional[_Union[USBPortSettings, _Mapping]] = ..., midi_port: _Optional[_Union[MIDIPortSettings, _Mapping]] = ...) -> None: ...

class IOSettingsMessage(_message.Message):
    __slots__ = ("action", "request_id", "settings", "xlr1_2_linked", "out3_4_linked")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    SETTINGS_FIELD_NUMBER: _ClassVar[int]
    XLR1_2_LINKED_FIELD_NUMBER: _ClassVar[int]
    OUT3_4_LINKED_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    settings: PortSettings
    xlr1_2_linked: bool
    out3_4_linked: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., settings: _Optional[_Union[PortSettings, _Mapping]] = ..., xlr1_2_linked: _Optional[bool] = ..., out3_4_linked: _Optional[bool] = ...) -> None: ...

class GridMessage(_message.Message):
    __slots__ = ("action", "request_id", "preset", "update_type")
    class UpdateType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        METER_UPDATE: _ClassVar[GridMessage.UpdateType]
    METER_UPDATE: GridMessage.UpdateType
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    PRESET_FIELD_NUMBER: _ClassVar[int]
    UPDATE_TYPE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    preset: _Preset_pb2.BinaryPreset
    update_type: GridMessage.UpdateType
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., preset: _Optional[_Union[_Preset_pb2.BinaryPreset, _Mapping]] = ..., update_type: _Optional[_Union[GridMessage.UpdateType, str]] = ...) -> None: ...

class RecallPresetMessage(_message.Message):
    __slots__ = ("action", "request_id", "preset", "reason")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    PRESET_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    preset: _Preset_pb2.BinaryPreset
    reason: RecallPresetReason.Enum
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., preset: _Optional[_Union[_Preset_pb2.BinaryPreset, _Mapping]] = ..., reason: _Optional[_Union[RecallPresetReason.Enum, str]] = ...) -> None: ...

class SceneMessage(_message.Message):
    __slots__ = ("action", "request_id", "selected_scene")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    SELECTED_SCENE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    selected_scene: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., selected_scene: _Optional[int] = ...) -> None: ...

class GridMoveElement(_message.Message):
    __slots__ = ("from_row", "from_col", "to_row", "to_col", "is_drop")
    FROM_ROW_FIELD_NUMBER: _ClassVar[int]
    FROM_COL_FIELD_NUMBER: _ClassVar[int]
    TO_ROW_FIELD_NUMBER: _ClassVar[int]
    TO_COL_FIELD_NUMBER: _ClassVar[int]
    IS_DROP_FIELD_NUMBER: _ClassVar[int]
    from_row: int
    from_col: int
    to_row: int
    to_col: int
    is_drop: bool
    def __init__(self, from_row: _Optional[int] = ..., from_col: _Optional[int] = ..., to_row: _Optional[int] = ..., to_col: _Optional[int] = ..., is_drop: _Optional[bool] = ...) -> None: ...

class GridMoveRow(_message.Message):
    __slots__ = ("modelIds",)
    MODELIDS_FIELD_NUMBER: _ClassVar[int]
    modelIds: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, modelIds: _Optional[_Iterable[int]] = ...) -> None: ...

class GridMoveGrid(_message.Message):
    __slots__ = ("rows",)
    ROWS_FIELD_NUMBER: _ClassVar[int]
    rows: _containers.RepeatedCompositeFieldContainer[GridMoveRow]
    def __init__(self, rows: _Optional[_Iterable[_Union[GridMoveRow, _Mapping]]] = ...) -> None: ...

class GridMoveMessage(_message.Message):
    __slots__ = ("move", "request_id", "grid")
    MOVE_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    GRID_FIELD_NUMBER: _ClassVar[int]
    move: _containers.RepeatedCompositeFieldContainer[GridMoveElement]
    request_id: int
    grid: GridMoveGrid
    def __init__(self, move: _Optional[_Iterable[_Union[GridMoveElement, _Mapping]]] = ..., request_id: _Optional[int] = ..., grid: _Optional[_Union[GridMoveGrid, _Mapping]] = ...) -> None: ...

class SetlistPositionMessage(_message.Message):
    __slots__ = ("action", "request_id", "folder_key", "position", "is_factory", "is_downloads", "key_in_downloads", "is_plugin", "key_in_plugin_folder")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    FOLDER_KEY_FIELD_NUMBER: _ClassVar[int]
    POSITION_FIELD_NUMBER: _ClassVar[int]
    IS_FACTORY_FIELD_NUMBER: _ClassVar[int]
    IS_DOWNLOADS_FIELD_NUMBER: _ClassVar[int]
    KEY_IN_DOWNLOADS_FIELD_NUMBER: _ClassVar[int]
    IS_PLUGIN_FIELD_NUMBER: _ClassVar[int]
    KEY_IN_PLUGIN_FOLDER_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    folder_key: str
    position: int
    is_factory: bool
    is_downloads: bool
    key_in_downloads: str
    is_plugin: bool
    key_in_plugin_folder: str
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., folder_key: _Optional[str] = ..., position: _Optional[int] = ..., is_factory: _Optional[bool] = ..., is_downloads: _Optional[bool] = ..., key_in_downloads: _Optional[str] = ..., is_plugin: _Optional[bool] = ..., key_in_plugin_folder: _Optional[str] = ...) -> None: ...

class DSPCommsDiagnosticsMessage(_message.Message):
    __slots__ = ("status1", "status2", "status3", "status4", "process_cpu", "internal_heap_usage", "external_heap_usage", "internal_pm_heap_usage", "process_cpu_max", "ext_dma_usage", "error_flags")
    STATUS1_FIELD_NUMBER: _ClassVar[int]
    STATUS2_FIELD_NUMBER: _ClassVar[int]
    STATUS3_FIELD_NUMBER: _ClassVar[int]
    STATUS4_FIELD_NUMBER: _ClassVar[int]
    PROCESS_CPU_FIELD_NUMBER: _ClassVar[int]
    INTERNAL_HEAP_USAGE_FIELD_NUMBER: _ClassVar[int]
    EXTERNAL_HEAP_USAGE_FIELD_NUMBER: _ClassVar[int]
    INTERNAL_PM_HEAP_USAGE_FIELD_NUMBER: _ClassVar[int]
    PROCESS_CPU_MAX_FIELD_NUMBER: _ClassVar[int]
    EXT_DMA_USAGE_FIELD_NUMBER: _ClassVar[int]
    ERROR_FLAGS_FIELD_NUMBER: _ClassVar[int]
    status1: int
    status2: int
    status3: int
    status4: int
    process_cpu: float
    internal_heap_usage: float
    external_heap_usage: float
    internal_pm_heap_usage: float
    process_cpu_max: float
    ext_dma_usage: float
    error_flags: int
    def __init__(self, status1: _Optional[int] = ..., status2: _Optional[int] = ..., status3: _Optional[int] = ..., status4: _Optional[int] = ..., process_cpu: _Optional[float] = ..., internal_heap_usage: _Optional[float] = ..., external_heap_usage: _Optional[float] = ..., internal_pm_heap_usage: _Optional[float] = ..., process_cpu_max: _Optional[float] = ..., ext_dma_usage: _Optional[float] = ..., error_flags: _Optional[int] = ...) -> None: ...

class SOC2ARMCommsDiagnosticsMessage(_message.Message):
    __slots__ = ("USBConnected", "inReadIdx", "inWriteIdx", "outReadIdx", "outWriteIdx", "USBAudioRxFrame", "USBAudioTxFrame", "USBAudioTxFrameSkipped", "USBAudioTxFrameAborted", "USBAudioOutRdWrDistanceAverage", "USBAudioRdWrMinNumSamples", "USBAudioRdWrMaxNumSamples", "USBAudioPlusOneSampleCount", "USBAudioMinusOneSampleCount", "USBAudioFeedbackState", "USBAudioStreamingEPEnabled", "USBAudioStreamingEPDisabled", "USBMidiOutCount", "USBMidiInCount", "USBHIDInCount", "USBHIDOutCount", "USBHIDInDroppedCount", "USBHIDOutDroppedCount")
    USBCONNECTED_FIELD_NUMBER: _ClassVar[int]
    INREADIDX_FIELD_NUMBER: _ClassVar[int]
    INWRITEIDX_FIELD_NUMBER: _ClassVar[int]
    OUTREADIDX_FIELD_NUMBER: _ClassVar[int]
    OUTWRITEIDX_FIELD_NUMBER: _ClassVar[int]
    USBAUDIORXFRAME_FIELD_NUMBER: _ClassVar[int]
    USBAUDIOTXFRAME_FIELD_NUMBER: _ClassVar[int]
    USBAUDIOTXFRAMESKIPPED_FIELD_NUMBER: _ClassVar[int]
    USBAUDIOTXFRAMEABORTED_FIELD_NUMBER: _ClassVar[int]
    USBAUDIOOUTRDWRDISTANCEAVERAGE_FIELD_NUMBER: _ClassVar[int]
    USBAUDIORDWRMINNUMSAMPLES_FIELD_NUMBER: _ClassVar[int]
    USBAUDIORDWRMAXNUMSAMPLES_FIELD_NUMBER: _ClassVar[int]
    USBAUDIOPLUSONESAMPLECOUNT_FIELD_NUMBER: _ClassVar[int]
    USBAUDIOMINUSONESAMPLECOUNT_FIELD_NUMBER: _ClassVar[int]
    USBAUDIOFEEDBACKSTATE_FIELD_NUMBER: _ClassVar[int]
    USBAUDIOSTREAMINGEPENABLED_FIELD_NUMBER: _ClassVar[int]
    USBAUDIOSTREAMINGEPDISABLED_FIELD_NUMBER: _ClassVar[int]
    USBMIDIOUTCOUNT_FIELD_NUMBER: _ClassVar[int]
    USBMIDIINCOUNT_FIELD_NUMBER: _ClassVar[int]
    USBHIDINCOUNT_FIELD_NUMBER: _ClassVar[int]
    USBHIDOUTCOUNT_FIELD_NUMBER: _ClassVar[int]
    USBHIDINDROPPEDCOUNT_FIELD_NUMBER: _ClassVar[int]
    USBHIDOUTDROPPEDCOUNT_FIELD_NUMBER: _ClassVar[int]
    USBConnected: int
    inReadIdx: int
    inWriteIdx: int
    outReadIdx: int
    outWriteIdx: int
    USBAudioRxFrame: int
    USBAudioTxFrame: int
    USBAudioTxFrameSkipped: int
    USBAudioTxFrameAborted: int
    USBAudioOutRdWrDistanceAverage: int
    USBAudioRdWrMinNumSamples: int
    USBAudioRdWrMaxNumSamples: int
    USBAudioPlusOneSampleCount: int
    USBAudioMinusOneSampleCount: int
    USBAudioFeedbackState: int
    USBAudioStreamingEPEnabled: int
    USBAudioStreamingEPDisabled: int
    USBMidiOutCount: int
    USBMidiInCount: int
    USBHIDInCount: int
    USBHIDOutCount: int
    USBHIDInDroppedCount: int
    USBHIDOutDroppedCount: int
    def __init__(self, USBConnected: _Optional[int] = ..., inReadIdx: _Optional[int] = ..., inWriteIdx: _Optional[int] = ..., outReadIdx: _Optional[int] = ..., outWriteIdx: _Optional[int] = ..., USBAudioRxFrame: _Optional[int] = ..., USBAudioTxFrame: _Optional[int] = ..., USBAudioTxFrameSkipped: _Optional[int] = ..., USBAudioTxFrameAborted: _Optional[int] = ..., USBAudioOutRdWrDistanceAverage: _Optional[int] = ..., USBAudioRdWrMinNumSamples: _Optional[int] = ..., USBAudioRdWrMaxNumSamples: _Optional[int] = ..., USBAudioPlusOneSampleCount: _Optional[int] = ..., USBAudioMinusOneSampleCount: _Optional[int] = ..., USBAudioFeedbackState: _Optional[int] = ..., USBAudioStreamingEPEnabled: _Optional[int] = ..., USBAudioStreamingEPDisabled: _Optional[int] = ..., USBMidiOutCount: _Optional[int] = ..., USBMidiInCount: _Optional[int] = ..., USBHIDInCount: _Optional[int] = ..., USBHIDOutCount: _Optional[int] = ..., USBHIDInDroppedCount: _Optional[int] = ..., USBHIDOutDroppedCount: _Optional[int] = ...) -> None: ...

class DiagnosticsMessage(_message.Message):
    __slots__ = ("action", "request_id", "SOC1Core1Diagnostics", "SOC1Core2Diagnostics", "SOC2Core1Diagnostics", "SOC2Core2Diagnostics", "SOC2ARMCoreDiagnostics", "soc1_to_soc2_dropped_count")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    SOC1CORE1DIAGNOSTICS_FIELD_NUMBER: _ClassVar[int]
    SOC1CORE2DIAGNOSTICS_FIELD_NUMBER: _ClassVar[int]
    SOC2CORE1DIAGNOSTICS_FIELD_NUMBER: _ClassVar[int]
    SOC2CORE2DIAGNOSTICS_FIELD_NUMBER: _ClassVar[int]
    SOC2ARMCOREDIAGNOSTICS_FIELD_NUMBER: _ClassVar[int]
    SOC1_TO_SOC2_DROPPED_COUNT_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    SOC1Core1Diagnostics: DSPCommsDiagnosticsMessage
    SOC1Core2Diagnostics: DSPCommsDiagnosticsMessage
    SOC2Core1Diagnostics: DSPCommsDiagnosticsMessage
    SOC2Core2Diagnostics: DSPCommsDiagnosticsMessage
    SOC2ARMCoreDiagnostics: SOC2ARMCommsDiagnosticsMessage
    soc1_to_soc2_dropped_count: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., SOC1Core1Diagnostics: _Optional[_Union[DSPCommsDiagnosticsMessage, _Mapping]] = ..., SOC1Core2Diagnostics: _Optional[_Union[DSPCommsDiagnosticsMessage, _Mapping]] = ..., SOC2Core1Diagnostics: _Optional[_Union[DSPCommsDiagnosticsMessage, _Mapping]] = ..., SOC2Core2Diagnostics: _Optional[_Union[DSPCommsDiagnosticsMessage, _Mapping]] = ..., SOC2ARMCoreDiagnostics: _Optional[_Union[SOC2ARMCommsDiagnosticsMessage, _Mapping]] = ..., soc1_to_soc2_dropped_count: _Optional[int] = ...) -> None: ...

class ProductionAutomationModeMessage(_message.Message):
    __slots__ = ("enable", "request_id")
    ENABLE_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    enable: bool
    request_id: int
    def __init__(self, enable: _Optional[bool] = ..., request_id: _Optional[int] = ...) -> None: ...

class ProductDependency(_message.Message):
    __slots__ = ("hash", "missing", "visible", "published", "cloud_id", "name", "product_type")
    HASH_FIELD_NUMBER: _ClassVar[int]
    MISSING_FIELD_NUMBER: _ClassVar[int]
    VISIBLE_FIELD_NUMBER: _ClassVar[int]
    PUBLISHED_FIELD_NUMBER: _ClassVar[int]
    CLOUD_ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_TYPE_FIELD_NUMBER: _ClassVar[int]
    hash: str
    missing: int
    visible: int
    published: int
    cloud_id: str
    name: str
    product_type: str
    def __init__(self, hash: _Optional[str] = ..., missing: _Optional[int] = ..., visible: _Optional[int] = ..., published: _Optional[int] = ..., cloud_id: _Optional[str] = ..., name: _Optional[str] = ..., product_type: _Optional[str] = ...) -> None: ...

class ProductData(_message.Message):
    __slots__ = ("tags", "factory_dependencies", "product_dependencies", "key", "index", "name", "author", "author_id", "coros_version", "date", "gain", "cloud_id", "description", "shared_by", "instrument", "device", "extraMetadata", "old_key", "is_readonly", "version", "date_ms_since_epoch")
    TAGS_FIELD_NUMBER: _ClassVar[int]
    FACTORY_DEPENDENCIES_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_DEPENDENCIES_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    INDEX_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    AUTHOR_FIELD_NUMBER: _ClassVar[int]
    AUTHOR_ID_FIELD_NUMBER: _ClassVar[int]
    COROS_VERSION_FIELD_NUMBER: _ClassVar[int]
    DATE_FIELD_NUMBER: _ClassVar[int]
    GAIN_FIELD_NUMBER: _ClassVar[int]
    CLOUD_ID_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    SHARED_BY_FIELD_NUMBER: _ClassVar[int]
    INSTRUMENT_FIELD_NUMBER: _ClassVar[int]
    DEVICE_FIELD_NUMBER: _ClassVar[int]
    EXTRAMETADATA_FIELD_NUMBER: _ClassVar[int]
    OLD_KEY_FIELD_NUMBER: _ClassVar[int]
    IS_READONLY_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    DATE_MS_SINCE_EPOCH_FIELD_NUMBER: _ClassVar[int]
    tags: _containers.RepeatedScalarFieldContainer[str]
    factory_dependencies: _containers.RepeatedCompositeFieldContainer[ProductDependency]
    product_dependencies: _containers.RepeatedCompositeFieldContainer[ProductDependency]
    key: str
    index: int
    name: str
    author: str
    author_id: str
    coros_version: str
    date: str
    gain: int
    cloud_id: str
    description: str
    shared_by: str
    instrument: int
    device: int
    extraMetadata: bytes
    old_key: str
    is_readonly: bool
    version: str
    date_ms_since_epoch: int
    def __init__(self, tags: _Optional[_Iterable[str]] = ..., factory_dependencies: _Optional[_Iterable[_Union[ProductDependency, _Mapping]]] = ..., product_dependencies: _Optional[_Iterable[_Union[ProductDependency, _Mapping]]] = ..., key: _Optional[str] = ..., index: _Optional[int] = ..., name: _Optional[str] = ..., author: _Optional[str] = ..., author_id: _Optional[str] = ..., coros_version: _Optional[str] = ..., date: _Optional[str] = ..., gain: _Optional[int] = ..., cloud_id: _Optional[str] = ..., description: _Optional[str] = ..., shared_by: _Optional[str] = ..., instrument: _Optional[int] = ..., device: _Optional[int] = ..., extraMetadata: _Optional[bytes] = ..., old_key: _Optional[str] = ..., is_readonly: _Optional[bool] = ..., version: _Optional[str] = ..., date_ms_since_epoch: _Optional[int] = ...) -> None: ...

class FolderInfo(_message.Message):
    __slots__ = ("files", "key", "parent_key", "name", "is_factory", "is_downloads", "is_user_default", "is_cloud", "is_favorites", "is_plugin")
    FILES_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    PARENT_KEY_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    IS_FACTORY_FIELD_NUMBER: _ClassVar[int]
    IS_DOWNLOADS_FIELD_NUMBER: _ClassVar[int]
    IS_USER_DEFAULT_FIELD_NUMBER: _ClassVar[int]
    IS_CLOUD_FIELD_NUMBER: _ClassVar[int]
    IS_FAVORITES_FIELD_NUMBER: _ClassVar[int]
    IS_PLUGIN_FIELD_NUMBER: _ClassVar[int]
    files: _containers.RepeatedCompositeFieldContainer[ProductData]
    key: str
    parent_key: str
    name: str
    is_factory: bool
    is_downloads: bool
    is_user_default: bool
    is_cloud: bool
    is_favorites: bool
    is_plugin: bool
    def __init__(self, files: _Optional[_Iterable[_Union[ProductData, _Mapping]]] = ..., key: _Optional[str] = ..., parent_key: _Optional[str] = ..., name: _Optional[str] = ..., is_factory: _Optional[bool] = ..., is_downloads: _Optional[bool] = ..., is_user_default: _Optional[bool] = ..., is_cloud: _Optional[bool] = ..., is_favorites: _Optional[bool] = ..., is_plugin: _Optional[bool] = ...) -> None: ...

class FileMessage(_message.Message):
    __slots__ = ("action", "request_id", "type", "folder", "to_folder", "short_listing", "ir_payload", "preset_payload", "total_bulk_create_count", "delete_from_library")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    FOLDER_FIELD_NUMBER: _ClassVar[int]
    TO_FOLDER_FIELD_NUMBER: _ClassVar[int]
    SHORT_LISTING_FIELD_NUMBER: _ClassVar[int]
    IR_PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    PRESET_PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    TOTAL_BULK_CREATE_COUNT_FIELD_NUMBER: _ClassVar[int]
    DELETE_FROM_LIBRARY_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    type: int
    folder: FolderInfo
    to_folder: FolderInfo
    short_listing: bool
    ir_payload: bytes
    preset_payload: _Preset_pb2.BinaryPreset
    total_bulk_create_count: int
    delete_from_library: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., type: _Optional[int] = ..., folder: _Optional[_Union[FolderInfo, _Mapping]] = ..., to_folder: _Optional[_Union[FolderInfo, _Mapping]] = ..., short_listing: _Optional[bool] = ..., ir_payload: _Optional[bytes] = ..., preset_payload: _Optional[_Union[_Preset_pb2.BinaryPreset, _Mapping]] = ..., total_bulk_create_count: _Optional[int] = ..., delete_from_library: _Optional[bool] = ...) -> None: ...

class BulkOperationMessage(_message.Message):
    __slots__ = ("action", "request_id", "progress_message", "blocking", "cancellable", "progress", "finished", "is_multiselection_active", "type", "source_folder", "destination_folder")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    PROGRESS_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    BLOCKING_FIELD_NUMBER: _ClassVar[int]
    CANCELLABLE_FIELD_NUMBER: _ClassVar[int]
    PROGRESS_FIELD_NUMBER: _ClassVar[int]
    FINISHED_FIELD_NUMBER: _ClassVar[int]
    IS_MULTISELECTION_ACTIVE_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FOLDER_FIELD_NUMBER: _ClassVar[int]
    DESTINATION_FOLDER_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    progress_message: str
    blocking: bool
    cancellable: bool
    progress: float
    finished: bool
    is_multiselection_active: bool
    type: int
    source_folder: FolderInfo
    destination_folder: FolderInfo
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., progress_message: _Optional[str] = ..., blocking: _Optional[bool] = ..., cancellable: _Optional[bool] = ..., progress: _Optional[float] = ..., finished: _Optional[bool] = ..., is_multiselection_active: _Optional[bool] = ..., type: _Optional[int] = ..., source_folder: _Optional[_Union[FolderInfo, _Mapping]] = ..., destination_folder: _Optional[_Union[FolderInfo, _Mapping]] = ...) -> None: ...

class IOMeterMessage(_message.Message):
    __slots__ = ("action", "request_id", "input_1", "input_2", "return_1", "return_2", "xlr_1", "xlr_1_limiter", "xlr_2", "xlr_2_limiter", "out_3", "out_3_limiter", "out_4", "out_4_limiter", "send_1", "send_2", "hp_l", "hp_r", "hp_limiter_active", "usb_output_1l", "usb_output_1r", "usb_output_2l", "usb_output_2r", "usb_output_3l", "usb_output_3r", "usb_output_4l", "usb_output_4r", "usb_input_1l", "usb_input_1r", "usb_input_2l", "usb_input_2r", "usb_input_3l", "usb_input_3r", "usb_input_4l", "usb_input_4r", "grid_xlr_1", "grid_xlr_2", "grid_out_3", "grid_out_4", "grid_send_1", "grid_send_2")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    INPUT_1_FIELD_NUMBER: _ClassVar[int]
    INPUT_2_FIELD_NUMBER: _ClassVar[int]
    RETURN_1_FIELD_NUMBER: _ClassVar[int]
    RETURN_2_FIELD_NUMBER: _ClassVar[int]
    XLR_1_FIELD_NUMBER: _ClassVar[int]
    XLR_1_LIMITER_FIELD_NUMBER: _ClassVar[int]
    XLR_2_FIELD_NUMBER: _ClassVar[int]
    XLR_2_LIMITER_FIELD_NUMBER: _ClassVar[int]
    OUT_3_FIELD_NUMBER: _ClassVar[int]
    OUT_3_LIMITER_FIELD_NUMBER: _ClassVar[int]
    OUT_4_FIELD_NUMBER: _ClassVar[int]
    OUT_4_LIMITER_FIELD_NUMBER: _ClassVar[int]
    SEND_1_FIELD_NUMBER: _ClassVar[int]
    SEND_2_FIELD_NUMBER: _ClassVar[int]
    HP_L_FIELD_NUMBER: _ClassVar[int]
    HP_R_FIELD_NUMBER: _ClassVar[int]
    HP_LIMITER_ACTIVE_FIELD_NUMBER: _ClassVar[int]
    USB_OUTPUT_1L_FIELD_NUMBER: _ClassVar[int]
    USB_OUTPUT_1R_FIELD_NUMBER: _ClassVar[int]
    USB_OUTPUT_2L_FIELD_NUMBER: _ClassVar[int]
    USB_OUTPUT_2R_FIELD_NUMBER: _ClassVar[int]
    USB_OUTPUT_3L_FIELD_NUMBER: _ClassVar[int]
    USB_OUTPUT_3R_FIELD_NUMBER: _ClassVar[int]
    USB_OUTPUT_4L_FIELD_NUMBER: _ClassVar[int]
    USB_OUTPUT_4R_FIELD_NUMBER: _ClassVar[int]
    USB_INPUT_1L_FIELD_NUMBER: _ClassVar[int]
    USB_INPUT_1R_FIELD_NUMBER: _ClassVar[int]
    USB_INPUT_2L_FIELD_NUMBER: _ClassVar[int]
    USB_INPUT_2R_FIELD_NUMBER: _ClassVar[int]
    USB_INPUT_3L_FIELD_NUMBER: _ClassVar[int]
    USB_INPUT_3R_FIELD_NUMBER: _ClassVar[int]
    USB_INPUT_4L_FIELD_NUMBER: _ClassVar[int]
    USB_INPUT_4R_FIELD_NUMBER: _ClassVar[int]
    GRID_XLR_1_FIELD_NUMBER: _ClassVar[int]
    GRID_XLR_2_FIELD_NUMBER: _ClassVar[int]
    GRID_OUT_3_FIELD_NUMBER: _ClassVar[int]
    GRID_OUT_4_FIELD_NUMBER: _ClassVar[int]
    GRID_SEND_1_FIELD_NUMBER: _ClassVar[int]
    GRID_SEND_2_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    input_1: float
    input_2: float
    return_1: float
    return_2: float
    xlr_1: float
    xlr_1_limiter: float
    xlr_2: float
    xlr_2_limiter: float
    out_3: float
    out_3_limiter: float
    out_4: float
    out_4_limiter: float
    send_1: float
    send_2: float
    hp_l: float
    hp_r: float
    hp_limiter_active: bool
    usb_output_1l: float
    usb_output_1r: float
    usb_output_2l: float
    usb_output_2r: float
    usb_output_3l: float
    usb_output_3r: float
    usb_output_4l: float
    usb_output_4r: float
    usb_input_1l: float
    usb_input_1r: float
    usb_input_2l: float
    usb_input_2r: float
    usb_input_3l: float
    usb_input_3r: float
    usb_input_4l: float
    usb_input_4r: float
    grid_xlr_1: float
    grid_xlr_2: float
    grid_out_3: float
    grid_out_4: float
    grid_send_1: float
    grid_send_2: float
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., input_1: _Optional[float] = ..., input_2: _Optional[float] = ..., return_1: _Optional[float] = ..., return_2: _Optional[float] = ..., xlr_1: _Optional[float] = ..., xlr_1_limiter: _Optional[float] = ..., xlr_2: _Optional[float] = ..., xlr_2_limiter: _Optional[float] = ..., out_3: _Optional[float] = ..., out_3_limiter: _Optional[float] = ..., out_4: _Optional[float] = ..., out_4_limiter: _Optional[float] = ..., send_1: _Optional[float] = ..., send_2: _Optional[float] = ..., hp_l: _Optional[float] = ..., hp_r: _Optional[float] = ..., hp_limiter_active: _Optional[bool] = ..., usb_output_1l: _Optional[float] = ..., usb_output_1r: _Optional[float] = ..., usb_output_2l: _Optional[float] = ..., usb_output_2r: _Optional[float] = ..., usb_output_3l: _Optional[float] = ..., usb_output_3r: _Optional[float] = ..., usb_output_4l: _Optional[float] = ..., usb_output_4r: _Optional[float] = ..., usb_input_1l: _Optional[float] = ..., usb_input_1r: _Optional[float] = ..., usb_input_2l: _Optional[float] = ..., usb_input_2r: _Optional[float] = ..., usb_input_3l: _Optional[float] = ..., usb_input_3r: _Optional[float] = ..., usb_input_4l: _Optional[float] = ..., usb_input_4r: _Optional[float] = ..., grid_xlr_1: _Optional[float] = ..., grid_xlr_2: _Optional[float] = ..., grid_out_3: _Optional[float] = ..., grid_out_4: _Optional[float] = ..., grid_send_1: _Optional[float] = ..., grid_send_2: _Optional[float] = ...) -> None: ...

class AvailableModes(_message.Message):
    __slots__ = ("modes",)
    MODES_FIELD_NUMBER: _ClassVar[int]
    modes: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, modes: _Optional[_Iterable[int]] = ...) -> None: ...

class ModeMessage(_message.Message):
    __slots__ = ("action", "request_id", "mode", "available_modes", "atma_page")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    AVAILABLE_MODES_FIELD_NUMBER: _ClassVar[int]
    ATMA_PAGE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    mode: int
    available_modes: AvailableModes
    atma_page: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., mode: _Optional[int] = ..., available_modes: _Optional[_Union[AvailableModes, _Mapping]] = ..., atma_page: _Optional[int] = ...) -> None: ...

class EnableCaptureOutMessage(_message.Message):
    __slots__ = ("enable", "request_id")
    ENABLE_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    enable: bool
    request_id: int
    def __init__(self, enable: _Optional[bool] = ..., request_id: _Optional[int] = ...) -> None: ...

class MasterVolumeMessage(_message.Message):
    __slots__ = ("action", "request_id", "volume", "engaged", "calibrate")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    ENGAGED_FIELD_NUMBER: _ClassVar[int]
    CALIBRATE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    volume: float
    engaged: bool
    calibrate: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., volume: _Optional[float] = ..., engaged: _Optional[bool] = ..., calibrate: _Optional[bool] = ...) -> None: ...

class TunerMessage(_message.Message):
    __slots__ = ("action", "request_id", "input_port_id", "frequency", "mute", "enable_meter", "meter")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    INPUT_PORT_ID_FIELD_NUMBER: _ClassVar[int]
    FREQUENCY_FIELD_NUMBER: _ClassVar[int]
    MUTE_FIELD_NUMBER: _ClassVar[int]
    ENABLE_METER_FIELD_NUMBER: _ClassVar[int]
    METER_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    input_port_id: int
    frequency: float
    mute: bool
    enable_meter: bool
    meter: float
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., input_port_id: _Optional[int] = ..., frequency: _Optional[float] = ..., mute: _Optional[bool] = ..., enable_meter: _Optional[bool] = ..., meter: _Optional[float] = ...) -> None: ...

class AuthorizationToken(_message.Message):
    __slots__ = ("access_token", "refresh_token", "expires_in")
    ACCESS_TOKEN_FIELD_NUMBER: _ClassVar[int]
    REFRESH_TOKEN_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_IN_FIELD_NUMBER: _ClassVar[int]
    access_token: str
    refresh_token: str
    expires_in: int
    def __init__(self, access_token: _Optional[str] = ..., refresh_token: _Optional[str] = ..., expires_in: _Optional[int] = ...) -> None: ...

class CloudLoginMessage(_message.Message):
    __slots__ = ("action", "request_id", "username", "token")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    USERNAME_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    username: str
    token: AuthorizationToken
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., username: _Optional[str] = ..., token: _Optional[_Union[AuthorizationToken, _Mapping]] = ...) -> None: ...

class DefaultParametersModel(_message.Message):
    __slots__ = ("id", "model")
    ID_FIELD_NUMBER: _ClassVar[int]
    MODEL_FIELD_NUMBER: _ClassVar[int]
    id: str
    model: _Preset_pb2.Model
    def __init__(self, id: _Optional[str] = ..., model: _Optional[_Union[_Preset_pb2.Model, _Mapping]] = ...) -> None: ...

class DefaultParametersMessage(_message.Message):
    __slots__ = ("action", "row", "column", "all_defaults", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    ROW_FIELD_NUMBER: _ClassVar[int]
    COLUMN_FIELD_NUMBER: _ClassVar[int]
    ALL_DEFAULTS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    row: int
    column: int
    all_defaults: _containers.RepeatedCompositeFieldContainer[DefaultParametersModel]
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., row: _Optional[int] = ..., column: _Optional[int] = ..., all_defaults: _Optional[_Iterable[_Union[DefaultParametersModel, _Mapping]]] = ..., request_id: _Optional[int] = ...) -> None: ...

class RecentsFavoritesItem(_message.Message):
    __slots__ = ("name", "folder_key", "folder_name", "is_factory", "is_plugin")
    NAME_FIELD_NUMBER: _ClassVar[int]
    FOLDER_KEY_FIELD_NUMBER: _ClassVar[int]
    FOLDER_NAME_FIELD_NUMBER: _ClassVar[int]
    IS_FACTORY_FIELD_NUMBER: _ClassVar[int]
    IS_PLUGIN_FIELD_NUMBER: _ClassVar[int]
    name: str
    folder_key: str
    folder_name: str
    is_factory: bool
    is_plugin: bool
    def __init__(self, name: _Optional[str] = ..., folder_key: _Optional[str] = ..., folder_name: _Optional[str] = ..., is_factory: _Optional[bool] = ..., is_plugin: _Optional[bool] = ...) -> None: ...

class RecentsFavoritesMessage(_message.Message):
    __slots__ = ("action", "is_favorites", "items", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    IS_FAVORITES_FIELD_NUMBER: _ClassVar[int]
    ITEMS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    is_favorites: bool
    items: _containers.RepeatedCompositeFieldContainer[RecentsFavoritesItem]
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., is_favorites: _Optional[bool] = ..., items: _Optional[_Iterable[_Union[RecentsFavoritesItem, _Mapping]]] = ..., request_id: _Optional[int] = ...) -> None: ...

class UndoRedoMessage(_message.Message):
    __slots__ = ("action", "undo_frames", "redo_frames", "request_id", "undo", "redo")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    UNDO_FRAMES_FIELD_NUMBER: _ClassVar[int]
    REDO_FRAMES_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    UNDO_FIELD_NUMBER: _ClassVar[int]
    REDO_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    undo_frames: _containers.RepeatedScalarFieldContainer[int]
    redo_frames: _containers.RepeatedScalarFieldContainer[int]
    request_id: int
    undo: bool
    redo: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., undo_frames: _Optional[_Iterable[int]] = ..., redo_frames: _Optional[_Iterable[int]] = ..., request_id: _Optional[int] = ..., undo: _Optional[bool] = ..., redo: _Optional[bool] = ...) -> None: ...

class SceneCopyMessage(_message.Message):
    __slots__ = ("action", "from_index", "to_index", "is_swap", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    FROM_INDEX_FIELD_NUMBER: _ClassVar[int]
    TO_INDEX_FIELD_NUMBER: _ClassVar[int]
    IS_SWAP_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    from_index: int
    to_index: int
    is_swap: bool
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., from_index: _Optional[int] = ..., to_index: _Optional[int] = ..., is_swap: _Optional[bool] = ..., request_id: _Optional[int] = ...) -> None: ...

class SceneLabelMessage(_message.Message):
    __slots__ = ("action", "index", "label", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    INDEX_FIELD_NUMBER: _ClassVar[int]
    LABEL_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    index: int
    label: str
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., index: _Optional[int] = ..., label: _Optional[str] = ..., request_id: _Optional[int] = ...) -> None: ...

class ShowGigViewMessage(_message.Message):
    __slots__ = ("action", "show", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    SHOW_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    show: bool
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., show: _Optional[bool] = ..., request_id: _Optional[int] = ...) -> None: ...

class ScreenshotMessage(_message.Message):
    __slots__ = ("action", "folder_name", "is_factory", "index", "request_id", "png")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    FOLDER_NAME_FIELD_NUMBER: _ClassVar[int]
    IS_FACTORY_FIELD_NUMBER: _ClassVar[int]
    INDEX_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    PNG_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    folder_name: str
    is_factory: bool
    index: int
    request_id: int
    png: bytes
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., folder_name: _Optional[str] = ..., is_factory: _Optional[bool] = ..., index: _Optional[int] = ..., request_id: _Optional[int] = ..., png: _Optional[bytes] = ...) -> None: ...

class CPUColumnLoad(_message.Message):
    __slots__ = ("cpu_load", "is_on_core2")
    CPU_LOAD_FIELD_NUMBER: _ClassVar[int]
    IS_ON_CORE2_FIELD_NUMBER: _ClassVar[int]
    cpu_load: float
    is_on_core2: bool
    def __init__(self, cpu_load: _Optional[float] = ..., is_on_core2: _Optional[bool] = ...) -> None: ...

class CPUChainLoad(_message.Message):
    __slots__ = ("columns",)
    COLUMNS_FIELD_NUMBER: _ClassVar[int]
    columns: _containers.RepeatedCompositeFieldContainer[CPUColumnLoad]
    def __init__(self, columns: _Optional[_Iterable[_Union[CPUColumnLoad, _Mapping]]] = ...) -> None: ...

class CPULoadMessage(_message.Message):
    __slots__ = ("action", "chains", "request_id", "cpu_total_load")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    CHAINS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    CPU_TOTAL_LOAD_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    chains: _containers.RepeatedCompositeFieldContainer[CPUChainLoad]
    request_id: int
    cpu_total_load: float
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., chains: _Optional[_Iterable[_Union[CPUChainLoad, _Mapping]]] = ..., request_id: _Optional[int] = ..., cpu_total_load: _Optional[float] = ...) -> None: ...

class ShowTunerMessage(_message.Message):
    __slots__ = ("action", "show", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    SHOW_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    show: bool
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., show: _Optional[bool] = ..., request_id: _Optional[int] = ...) -> None: ...

class LooperStatus(_message.Message):
    __slots__ = ("state", "progress", "undo_progress", "duplicate_cycle", "num_duplicate_cycles", "one_shot_stopped", "redo_available", "loop_length", "free_samples", "in_reverse", "one_shot", "half_speed", "fixed_duplicate_cycles", "armed", "waiting_for_cycle", "undo_count", "max_write_displacement", "min_write_displacement", "events_waiting_for_quantize", "current_clock", "transition", "action")
    STATE_FIELD_NUMBER: _ClassVar[int]
    PROGRESS_FIELD_NUMBER: _ClassVar[int]
    UNDO_PROGRESS_FIELD_NUMBER: _ClassVar[int]
    DUPLICATE_CYCLE_FIELD_NUMBER: _ClassVar[int]
    NUM_DUPLICATE_CYCLES_FIELD_NUMBER: _ClassVar[int]
    ONE_SHOT_STOPPED_FIELD_NUMBER: _ClassVar[int]
    REDO_AVAILABLE_FIELD_NUMBER: _ClassVar[int]
    LOOP_LENGTH_FIELD_NUMBER: _ClassVar[int]
    FREE_SAMPLES_FIELD_NUMBER: _ClassVar[int]
    IN_REVERSE_FIELD_NUMBER: _ClassVar[int]
    ONE_SHOT_FIELD_NUMBER: _ClassVar[int]
    HALF_SPEED_FIELD_NUMBER: _ClassVar[int]
    FIXED_DUPLICATE_CYCLES_FIELD_NUMBER: _ClassVar[int]
    ARMED_FIELD_NUMBER: _ClassVar[int]
    WAITING_FOR_CYCLE_FIELD_NUMBER: _ClassVar[int]
    UNDO_COUNT_FIELD_NUMBER: _ClassVar[int]
    MAX_WRITE_DISPLACEMENT_FIELD_NUMBER: _ClassVar[int]
    MIN_WRITE_DISPLACEMENT_FIELD_NUMBER: _ClassVar[int]
    EVENTS_WAITING_FOR_QUANTIZE_FIELD_NUMBER: _ClassVar[int]
    CURRENT_CLOCK_FIELD_NUMBER: _ClassVar[int]
    TRANSITION_FIELD_NUMBER: _ClassVar[int]
    ACTION_FIELD_NUMBER: _ClassVar[int]
    state: int
    progress: float
    undo_progress: float
    duplicate_cycle: int
    num_duplicate_cycles: int
    one_shot_stopped: int
    redo_available: int
    loop_length: int
    free_samples: int
    in_reverse: int
    one_shot: int
    half_speed: int
    fixed_duplicate_cycles: int
    armed: int
    waiting_for_cycle: int
    undo_count: int
    max_write_displacement: float
    min_write_displacement: float
    events_waiting_for_quantize: int
    current_clock: int
    transition: int
    action: int
    def __init__(self, state: _Optional[int] = ..., progress: _Optional[float] = ..., undo_progress: _Optional[float] = ..., duplicate_cycle: _Optional[int] = ..., num_duplicate_cycles: _Optional[int] = ..., one_shot_stopped: _Optional[int] = ..., redo_available: _Optional[int] = ..., loop_length: _Optional[int] = ..., free_samples: _Optional[int] = ..., in_reverse: _Optional[int] = ..., one_shot: _Optional[int] = ..., half_speed: _Optional[int] = ..., fixed_duplicate_cycles: _Optional[int] = ..., armed: _Optional[int] = ..., waiting_for_cycle: _Optional[int] = ..., undo_count: _Optional[int] = ..., max_write_displacement: _Optional[float] = ..., min_write_displacement: _Optional[float] = ..., events_waiting_for_quantize: _Optional[int] = ..., current_clock: _Optional[int] = ..., transition: _Optional[int] = ..., action: _Optional[int] = ...) -> None: ...

class LooperMessage(_message.Message):
    __slots__ = ("action", "request_id", "status", "state", "one_shot_play", "sync_start_waiting", "quantize_enabled", "update_type")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    ONE_SHOT_PLAY_FIELD_NUMBER: _ClassVar[int]
    SYNC_START_WAITING_FIELD_NUMBER: _ClassVar[int]
    QUANTIZE_ENABLED_FIELD_NUMBER: _ClassVar[int]
    UPDATE_TYPE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    status: LooperStatus
    state: int
    one_shot_play: bool
    sync_start_waiting: bool
    quantize_enabled: bool
    update_type: LooperUpdateType.Enum
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., status: _Optional[_Union[LooperStatus, _Mapping]] = ..., state: _Optional[int] = ..., one_shot_play: _Optional[bool] = ..., sync_start_waiting: _Optional[bool] = ..., quantize_enabled: _Optional[bool] = ..., update_type: _Optional[_Union[LooperUpdateType.Enum, str]] = ...) -> None: ...

class ProductForwardHeaderPair(_message.Message):
    __slots__ = ("name", "value")
    NAME_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    name: str
    value: str
    def __init__(self, name: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

class ProductForwardRequest(_message.Message):
    __slots__ = ("operation", "url", "timeout", "is_multipart", "headers", "payload")
    OPERATION_FIELD_NUMBER: _ClassVar[int]
    URL_FIELD_NUMBER: _ClassVar[int]
    TIMEOUT_FIELD_NUMBER: _ClassVar[int]
    IS_MULTIPART_FIELD_NUMBER: _ClassVar[int]
    HEADERS_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    operation: HTTPOperation.Enum
    url: str
    timeout: int
    is_multipart: bool
    headers: _containers.RepeatedCompositeFieldContainer[ProductForwardHeaderPair]
    payload: bytes
    def __init__(self, operation: _Optional[_Union[HTTPOperation.Enum, str]] = ..., url: _Optional[str] = ..., timeout: _Optional[int] = ..., is_multipart: _Optional[bool] = ..., headers: _Optional[_Iterable[_Union[ProductForwardHeaderPair, _Mapping]]] = ..., payload: _Optional[bytes] = ...) -> None: ...

class ProductForwardResponse(_message.Message):
    __slots__ = ("payload", "error_code")
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    payload: bytes
    error_code: int
    def __init__(self, payload: _Optional[bytes] = ..., error_code: _Optional[int] = ...) -> None: ...

class ProductForwardMessage(_message.Message):
    __slots__ = ("action", "cloud_request_id", "request_id", "request", "response")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    CLOUD_REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    RESPONSE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    cloud_request_id: int
    request_id: int
    request: ProductForwardRequest
    response: ProductForwardResponse
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., cloud_request_id: _Optional[int] = ..., request_id: _Optional[int] = ..., request: _Optional[_Union[ProductForwardRequest, _Mapping]] = ..., response: _Optional[_Union[ProductForwardResponse, _Mapping]] = ...) -> None: ...

class BackupsForwardRequestType(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        CREATE_OR_UPDATE: _ClassVar[BackupsForwardRequestType.Enum]
        DOWNLOAD: _ClassVar[BackupsForwardRequestType.Enum]
        RENAME: _ClassVar[BackupsForwardRequestType.Enum]
        DELETE: _ClassVar[BackupsForwardRequestType.Enum]
        LIST: _ClassVar[BackupsForwardRequestType.Enum]
        FETCH_URL: _ClassVar[BackupsForwardRequestType.Enum]
        UPLOAD_STATUS: _ClassVar[BackupsForwardRequestType.Enum]
    CREATE_OR_UPDATE: BackupsForwardRequestType.Enum
    DOWNLOAD: BackupsForwardRequestType.Enum
    RENAME: BackupsForwardRequestType.Enum
    DELETE: BackupsForwardRequestType.Enum
    LIST: BackupsForwardRequestType.Enum
    FETCH_URL: BackupsForwardRequestType.Enum
    UPLOAD_STATUS: BackupsForwardRequestType.Enum
    def __init__(self) -> None: ...

class BackupsForwardRequest(_message.Message):
    __slots__ = ("type", "payload", "headers", "url", "is_last_chunk", "timeout")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    HEADERS_FIELD_NUMBER: _ClassVar[int]
    URL_FIELD_NUMBER: _ClassVar[int]
    IS_LAST_CHUNK_FIELD_NUMBER: _ClassVar[int]
    TIMEOUT_FIELD_NUMBER: _ClassVar[int]
    type: BackupsForwardRequestType.Enum
    payload: bytes
    headers: _containers.RepeatedCompositeFieldContainer[ProductForwardHeaderPair]
    url: str
    is_last_chunk: bool
    timeout: int
    def __init__(self, type: _Optional[_Union[BackupsForwardRequestType.Enum, str]] = ..., payload: _Optional[bytes] = ..., headers: _Optional[_Iterable[_Union[ProductForwardHeaderPair, _Mapping]]] = ..., url: _Optional[str] = ..., is_last_chunk: _Optional[bool] = ..., timeout: _Optional[int] = ...) -> None: ...

class BackupsForwardResponse(_message.Message):
    __slots__ = ("payload", "is_last_chunk", "error_code")
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    IS_LAST_CHUNK_FIELD_NUMBER: _ClassVar[int]
    ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    payload: bytes
    is_last_chunk: bool
    error_code: int
    def __init__(self, payload: _Optional[bytes] = ..., is_last_chunk: _Optional[bool] = ..., error_code: _Optional[int] = ...) -> None: ...

class BackupsForwardMessage(_message.Message):
    __slots__ = ("action", "backups_request_id", "request_id", "request", "response")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    BACKUPS_REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    RESPONSE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    backups_request_id: int
    request_id: int
    request: BackupsForwardRequest
    response: BackupsForwardResponse
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., backups_request_id: _Optional[int] = ..., request_id: _Optional[int] = ..., request: _Optional[_Union[BackupsForwardRequest, _Mapping]] = ..., response: _Optional[_Union[BackupsForwardResponse, _Mapping]] = ...) -> None: ...

class LogsForwardRequestType(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        FETCH_URLS: _ClassVar[LogsForwardRequestType.Enum]
        UPLOAD_LOGS: _ClassVar[LogsForwardRequestType.Enum]
        UPLOAD_COREDUMP: _ClassVar[LogsForwardRequestType.Enum]
    FETCH_URLS: LogsForwardRequestType.Enum
    UPLOAD_LOGS: LogsForwardRequestType.Enum
    UPLOAD_COREDUMP: LogsForwardRequestType.Enum
    def __init__(self) -> None: ...

class LogsForwardRequest(_message.Message):
    __slots__ = ("type", "payload", "headers", "url", "is_last_chunk", "timeout")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    HEADERS_FIELD_NUMBER: _ClassVar[int]
    URL_FIELD_NUMBER: _ClassVar[int]
    IS_LAST_CHUNK_FIELD_NUMBER: _ClassVar[int]
    TIMEOUT_FIELD_NUMBER: _ClassVar[int]
    type: LogsForwardRequestType.Enum
    payload: bytes
    headers: _containers.RepeatedCompositeFieldContainer[ProductForwardHeaderPair]
    url: str
    is_last_chunk: bool
    timeout: int
    def __init__(self, type: _Optional[_Union[LogsForwardRequestType.Enum, str]] = ..., payload: _Optional[bytes] = ..., headers: _Optional[_Iterable[_Union[ProductForwardHeaderPair, _Mapping]]] = ..., url: _Optional[str] = ..., is_last_chunk: _Optional[bool] = ..., timeout: _Optional[int] = ...) -> None: ...

class LogsForwardResponse(_message.Message):
    __slots__ = ("payload", "error_code")
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    payload: bytes
    error_code: int
    def __init__(self, payload: _Optional[bytes] = ..., error_code: _Optional[int] = ...) -> None: ...

class LogsForwardMessage(_message.Message):
    __slots__ = ("action", "logs_request_id", "request_id", "request", "response")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    LOGS_REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    RESPONSE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    logs_request_id: int
    request_id: int
    request: LogsForwardRequest
    response: LogsForwardResponse
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., logs_request_id: _Optional[int] = ..., request_id: _Optional[int] = ..., request: _Optional[_Union[LogsForwardRequest, _Mapping]] = ..., response: _Optional[_Union[LogsForwardResponse, _Mapping]] = ...) -> None: ...

class KeepAliveMessage(_message.Message):
    __slots__ = ("action", "is_online", "request_id", "timeout")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    IS_ONLINE_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    TIMEOUT_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    is_online: bool
    request_id: int
    timeout: float
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., is_online: _Optional[bool] = ..., request_id: _Optional[int] = ..., timeout: _Optional[float] = ...) -> None: ...

class GeneralMIDIMessage(_message.Message):
    __slots__ = ("msg", "source")
    MSG_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    msg: _containers.RepeatedCompositeFieldContainer[_Preset_pb2.MidiMessageInfo]
    source: int
    def __init__(self, msg: _Optional[_Iterable[_Union[_Preset_pb2.MidiMessageInfo, _Mapping]]] = ..., source: _Optional[int] = ...) -> None: ...

class GeneralMIDIMessages(_message.Message):
    __slots__ = ("messages",)
    MESSAGES_FIELD_NUMBER: _ClassVar[int]
    messages: _containers.RepeatedCompositeFieldContainer[GeneralMIDIMessage]
    def __init__(self, messages: _Optional[_Iterable[_Union[GeneralMIDIMessage, _Mapping]]] = ...) -> None: ...

class MIDISettingsMessage(_message.Message):
    __slots__ = ("action", "request_id", "preset_load_messages", "general_midi_messages")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    PRESET_LOAD_MESSAGES_FIELD_NUMBER: _ClassVar[int]
    GENERAL_MIDI_MESSAGES_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    preset_load_messages: GeneralMIDIMessages
    general_midi_messages: GeneralMIDIMessages
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., preset_load_messages: _Optional[_Union[GeneralMIDIMessages, _Mapping]] = ..., general_midi_messages: _Optional[_Union[GeneralMIDIMessages, _Mapping]] = ...) -> None: ...

class MetronomeStatusUpdate(_message.Message):
    __slots__ = ("is_enabled", "preroll_enabled", "current_beat", "current_bar", "current_tick", "count_in_beats_remaining", "count_in_bars_remaining")
    IS_ENABLED_FIELD_NUMBER: _ClassVar[int]
    PREROLL_ENABLED_FIELD_NUMBER: _ClassVar[int]
    CURRENT_BEAT_FIELD_NUMBER: _ClassVar[int]
    CURRENT_BAR_FIELD_NUMBER: _ClassVar[int]
    CURRENT_TICK_FIELD_NUMBER: _ClassVar[int]
    COUNT_IN_BEATS_REMAINING_FIELD_NUMBER: _ClassVar[int]
    COUNT_IN_BARS_REMAINING_FIELD_NUMBER: _ClassVar[int]
    is_enabled: int
    preroll_enabled: int
    current_beat: int
    current_bar: int
    current_tick: int
    count_in_beats_remaining: int
    count_in_bars_remaining: int
    def __init__(self, is_enabled: _Optional[int] = ..., preroll_enabled: _Optional[int] = ..., current_beat: _Optional[int] = ..., current_bar: _Optional[int] = ..., current_tick: _Optional[int] = ..., count_in_beats_remaining: _Optional[int] = ..., count_in_bars_remaining: _Optional[int] = ...) -> None: ...

class GlobalTempoMessage(_message.Message):
    __slots__ = ("action", "params", "request_id", "metronome_status")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    PARAMS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    METRONOME_STATUS_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    params: _containers.RepeatedCompositeFieldContainer[_Preset_pb2.Param]
    request_id: int
    metronome_status: MetronomeStatusUpdate
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., params: _Optional[_Iterable[_Union[_Preset_pb2.Param, _Mapping]]] = ..., request_id: _Optional[int] = ..., metronome_status: _Optional[_Union[MetronomeStatusUpdate, _Mapping]] = ...) -> None: ...

class PresetDirtyMessage(_message.Message):
    __slots__ = ("action", "is_dirty", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    IS_DIRTY_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    is_dirty: bool
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., is_dirty: _Optional[bool] = ..., request_id: _Optional[int] = ...) -> None: ...

class GlobalBypassRows(_message.Message):
    __slots__ = ("row1", "row2", "row3", "row4")
    ROW1_FIELD_NUMBER: _ClassVar[int]
    ROW2_FIELD_NUMBER: _ClassVar[int]
    ROW3_FIELD_NUMBER: _ClassVar[int]
    ROW4_FIELD_NUMBER: _ClassVar[int]
    row1: bool
    row2: bool
    row3: bool
    row4: bool
    def __init__(self, row1: _Optional[bool] = ..., row2: _Optional[bool] = ..., row3: _Optional[bool] = ..., row4: _Optional[bool] = ...) -> None: ...

class SceneBlockBypass(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        ALWAYS_OVERWRITE: _ClassVar[SceneBlockBypass.Enum]
        NONSTOMP_OVERWRITE: _ClassVar[SceneBlockBypass.Enum]
        NEVER_OVERWRITE: _ClassVar[SceneBlockBypass.Enum]
    ALWAYS_OVERWRITE: SceneBlockBypass.Enum
    NONSTOMP_OVERWRITE: SceneBlockBypass.Enum
    NEVER_OVERWRITE: SceneBlockBypass.Enum
    def __init__(self) -> None: ...

class CloudDomain(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        DEFAULT_DOMAIN: _ClassVar[CloudDomain.Enum]
        ALTERNATIVE_DOMAIN: _ClassVar[CloudDomain.Enum]
    DEFAULT_DOMAIN: CloudDomain.Enum
    ALTERNATIVE_DOMAIN: CloudDomain.Enum
    def __init__(self) -> None: ...

class PowerOptions(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        SHUTDOWN: _ClassVar[PowerOptions.Enum]
        REBOOT: _ClassVar[PowerOptions.Enum]
        STANDBY: _ClassVar[PowerOptions.Enum]
        WAKE_UP: _ClassVar[PowerOptions.Enum]
    SHUTDOWN: PowerOptions.Enum
    REBOOT: PowerOptions.Enum
    STANDBY: PowerOptions.Enum
    WAKE_UP: PowerOptions.Enum
    def __init__(self) -> None: ...

class AtmaPowerOnMode(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        POWER_BUTTON: _ClassVar[AtmaPowerOnMode.Enum]
        POWER_ON_WHEN_PLUGGED_IN: _ClassVar[AtmaPowerOnMode.Enum]
    POWER_BUTTON: AtmaPowerOnMode.Enum
    POWER_ON_WHEN_PLUGGED_IN: AtmaPowerOnMode.Enum
    def __init__(self) -> None: ...

class MasterVolumeAssignmentOptions(_message.Message):
    __slots__ = ("out12", "out34", "send12", "headphones")
    OUT12_FIELD_NUMBER: _ClassVar[int]
    OUT34_FIELD_NUMBER: _ClassVar[int]
    SEND12_FIELD_NUMBER: _ClassVar[int]
    HEADPHONES_FIELD_NUMBER: _ClassVar[int]
    out12: bool
    out34: bool
    send12: bool
    headphones: bool
    def __init__(self, out12: _Optional[bool] = ..., out34: _Optional[bool] = ..., send12: _Optional[bool] = ..., headphones: _Optional[bool] = ...) -> None: ...

class MidiClockOut(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        OFF: _ClassVar[MidiClockOut.Enum]
        MIDI_DIN_ONLY: _ClassVar[MidiClockOut.Enum]
        USB_MIDI_ONLY: _ClassVar[MidiClockOut.Enum]
        BOTH_USB_AND_DIN_MIDI: _ClassVar[MidiClockOut.Enum]
    OFF: MidiClockOut.Enum
    MIDI_DIN_ONLY: MidiClockOut.Enum
    USB_MIDI_ONLY: MidiClockOut.Enum
    BOTH_USB_AND_DIN_MIDI: MidiClockOut.Enum
    def __init__(self) -> None: ...

class DownloadDestinationFolder(_message.Message):
    __slots__ = ("key", "type")
    KEY_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    key: str
    type: int
    def __init__(self, key: _Optional[str] = ..., type: _Optional[int] = ...) -> None: ...

class StorageInfoType(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        PRESETS: _ClassVar[StorageInfoType.Enum]
        NEURAL_CAPTURES: _ClassVar[StorageInfoType.Enum]
        IMPULSE_RESPONSES: _ClassVar[StorageInfoType.Enum]
    PRESETS: StorageInfoType.Enum
    NEURAL_CAPTURES: StorageInfoType.Enum
    IMPULSE_RESPONSES: StorageInfoType.Enum
    def __init__(self) -> None: ...

class StorageInfoEntity(_message.Message):
    __slots__ = ("entity_type", "size_maximum", "size_current")
    ENTITY_TYPE_FIELD_NUMBER: _ClassVar[int]
    SIZE_MAXIMUM_FIELD_NUMBER: _ClassVar[int]
    SIZE_CURRENT_FIELD_NUMBER: _ClassVar[int]
    entity_type: StorageInfoType.Enum
    size_maximum: int
    size_current: int
    def __init__(self, entity_type: _Optional[_Union[StorageInfoType.Enum, str]] = ..., size_maximum: _Optional[int] = ..., size_current: _Optional[int] = ...) -> None: ...

class StorageInfo(_message.Message):
    __slots__ = ("total_storage_size_kb", "free_storage_size_kb", "storage_entities")
    TOTAL_STORAGE_SIZE_KB_FIELD_NUMBER: _ClassVar[int]
    FREE_STORAGE_SIZE_KB_FIELD_NUMBER: _ClassVar[int]
    STORAGE_ENTITIES_FIELD_NUMBER: _ClassVar[int]
    total_storage_size_kb: int
    free_storage_size_kb: int
    storage_entities: _containers.RepeatedCompositeFieldContainer[StorageInfoEntity]
    def __init__(self, total_storage_size_kb: _Optional[int] = ..., free_storage_size_kb: _Optional[int] = ..., storage_entities: _Optional[_Iterable[_Union[StorageInfoEntity, _Mapping]]] = ...) -> None: ...

class GeneralSettingsMessage(_message.Message):
    __slots__ = ("action", "download_destination_folders", "looper_stomp_assignments", "request_id", "reset_wifi_networks", "screen_brightness", "led_brightness", "lock_screen_and_volume_knob", "global_bypass_cab", "global_bypass_ir", "scene_block_bypass", "midi_over_usb", "midi_channel", "ignore_duplicate_pc", "power_option", "power_button_sensitivity", "reset_settings", "factory_reset", "available_disk_space", "total_disk_space", "internal_midi_clock_enabled", "cloud_endpoint", "master_volume_assignment", "stomp_mode_auto_assign", "swap_tempo_tuner_access", "midi_clock_out", "disable_internet_connection_check", "enable_dynamic_delay_compensation", "dimmed_led_brightness", "enable_preset_dimmed", "enable_scene_dimmed", "enable_stomp_dimmed", "atma_power_mode", "midi_clock_in_enabled", "atma_looper_lock_mode", "storage_info", "cloud_domain", "gig_view_stomp_access_enabled", "hold_timing")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    DOWNLOAD_DESTINATION_FOLDERS_FIELD_NUMBER: _ClassVar[int]
    LOOPER_STOMP_ASSIGNMENTS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    RESET_WIFI_NETWORKS_FIELD_NUMBER: _ClassVar[int]
    SCREEN_BRIGHTNESS_FIELD_NUMBER: _ClassVar[int]
    LED_BRIGHTNESS_FIELD_NUMBER: _ClassVar[int]
    LOCK_SCREEN_AND_VOLUME_KNOB_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_BYPASS_CAB_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_BYPASS_IR_FIELD_NUMBER: _ClassVar[int]
    SCENE_BLOCK_BYPASS_FIELD_NUMBER: _ClassVar[int]
    MIDI_OVER_USB_FIELD_NUMBER: _ClassVar[int]
    MIDI_CHANNEL_FIELD_NUMBER: _ClassVar[int]
    IGNORE_DUPLICATE_PC_FIELD_NUMBER: _ClassVar[int]
    POWER_OPTION_FIELD_NUMBER: _ClassVar[int]
    POWER_BUTTON_SENSITIVITY_FIELD_NUMBER: _ClassVar[int]
    RESET_SETTINGS_FIELD_NUMBER: _ClassVar[int]
    FACTORY_RESET_FIELD_NUMBER: _ClassVar[int]
    AVAILABLE_DISK_SPACE_FIELD_NUMBER: _ClassVar[int]
    TOTAL_DISK_SPACE_FIELD_NUMBER: _ClassVar[int]
    INTERNAL_MIDI_CLOCK_ENABLED_FIELD_NUMBER: _ClassVar[int]
    CLOUD_ENDPOINT_FIELD_NUMBER: _ClassVar[int]
    MASTER_VOLUME_ASSIGNMENT_FIELD_NUMBER: _ClassVar[int]
    STOMP_MODE_AUTO_ASSIGN_FIELD_NUMBER: _ClassVar[int]
    SWAP_TEMPO_TUNER_ACCESS_FIELD_NUMBER: _ClassVar[int]
    MIDI_CLOCK_OUT_FIELD_NUMBER: _ClassVar[int]
    DISABLE_INTERNET_CONNECTION_CHECK_FIELD_NUMBER: _ClassVar[int]
    ENABLE_DYNAMIC_DELAY_COMPENSATION_FIELD_NUMBER: _ClassVar[int]
    DIMMED_LED_BRIGHTNESS_FIELD_NUMBER: _ClassVar[int]
    ENABLE_PRESET_DIMMED_FIELD_NUMBER: _ClassVar[int]
    ENABLE_SCENE_DIMMED_FIELD_NUMBER: _ClassVar[int]
    ENABLE_STOMP_DIMMED_FIELD_NUMBER: _ClassVar[int]
    ATMA_POWER_MODE_FIELD_NUMBER: _ClassVar[int]
    MIDI_CLOCK_IN_ENABLED_FIELD_NUMBER: _ClassVar[int]
    ATMA_LOOPER_LOCK_MODE_FIELD_NUMBER: _ClassVar[int]
    STORAGE_INFO_FIELD_NUMBER: _ClassVar[int]
    CLOUD_DOMAIN_FIELD_NUMBER: _ClassVar[int]
    GIG_VIEW_STOMP_ACCESS_ENABLED_FIELD_NUMBER: _ClassVar[int]
    HOLD_TIMING_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    download_destination_folders: _containers.RepeatedCompositeFieldContainer[DownloadDestinationFolder]
    looper_stomp_assignments: _containers.RepeatedScalarFieldContainer[int]
    request_id: int
    reset_wifi_networks: bool
    screen_brightness: int
    led_brightness: int
    lock_screen_and_volume_knob: bool
    global_bypass_cab: GlobalBypassRows
    global_bypass_ir: GlobalBypassRows
    scene_block_bypass: SceneBlockBypass.Enum
    midi_over_usb: bool
    midi_channel: int
    ignore_duplicate_pc: bool
    power_option: PowerOptions.Enum
    power_button_sensitivity: int
    reset_settings: bool
    factory_reset: bool
    available_disk_space: float
    total_disk_space: float
    internal_midi_clock_enabled: bool
    cloud_endpoint: str
    master_volume_assignment: MasterVolumeAssignmentOptions
    stomp_mode_auto_assign: bool
    swap_tempo_tuner_access: bool
    midi_clock_out: MidiClockOut.Enum
    disable_internet_connection_check: bool
    enable_dynamic_delay_compensation: bool
    dimmed_led_brightness: int
    enable_preset_dimmed: bool
    enable_scene_dimmed: bool
    enable_stomp_dimmed: bool
    atma_power_mode: AtmaPowerOnMode.Enum
    midi_clock_in_enabled: bool
    atma_looper_lock_mode: bool
    storage_info: StorageInfo
    cloud_domain: CloudDomain.Enum
    gig_view_stomp_access_enabled: bool
    hold_timing: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., download_destination_folders: _Optional[_Iterable[_Union[DownloadDestinationFolder, _Mapping]]] = ..., looper_stomp_assignments: _Optional[_Iterable[int]] = ..., request_id: _Optional[int] = ..., reset_wifi_networks: _Optional[bool] = ..., screen_brightness: _Optional[int] = ..., led_brightness: _Optional[int] = ..., lock_screen_and_volume_knob: _Optional[bool] = ..., global_bypass_cab: _Optional[_Union[GlobalBypassRows, _Mapping]] = ..., global_bypass_ir: _Optional[_Union[GlobalBypassRows, _Mapping]] = ..., scene_block_bypass: _Optional[_Union[SceneBlockBypass.Enum, str]] = ..., midi_over_usb: _Optional[bool] = ..., midi_channel: _Optional[int] = ..., ignore_duplicate_pc: _Optional[bool] = ..., power_option: _Optional[_Union[PowerOptions.Enum, str]] = ..., power_button_sensitivity: _Optional[int] = ..., reset_settings: _Optional[bool] = ..., factory_reset: _Optional[bool] = ..., available_disk_space: _Optional[float] = ..., total_disk_space: _Optional[float] = ..., internal_midi_clock_enabled: _Optional[bool] = ..., cloud_endpoint: _Optional[str] = ..., master_volume_assignment: _Optional[_Union[MasterVolumeAssignmentOptions, _Mapping]] = ..., stomp_mode_auto_assign: _Optional[bool] = ..., swap_tempo_tuner_access: _Optional[bool] = ..., midi_clock_out: _Optional[_Union[MidiClockOut.Enum, str]] = ..., disable_internet_connection_check: _Optional[bool] = ..., enable_dynamic_delay_compensation: _Optional[bool] = ..., dimmed_led_brightness: _Optional[int] = ..., enable_preset_dimmed: _Optional[bool] = ..., enable_scene_dimmed: _Optional[bool] = ..., enable_stomp_dimmed: _Optional[bool] = ..., atma_power_mode: _Optional[_Union[AtmaPowerOnMode.Enum, str]] = ..., midi_clock_in_enabled: _Optional[bool] = ..., atma_looper_lock_mode: _Optional[bool] = ..., storage_info: _Optional[_Union[StorageInfo, _Mapping]] = ..., cloud_domain: _Optional[_Union[CloudDomain.Enum, str]] = ..., gig_view_stomp_access_enabled: _Optional[bool] = ..., hold_timing: _Optional[int] = ...) -> None: ...

class ModuleStatsItem(_message.Message):
    __slots__ = ("id", "cpu_percent", "dm_heap_bytes", "pm_heap_bytes", "sd_heap_bytes", "dmda_bytes", "pmda_bytes", "pmco_bytes", "edma_percent", "singletons", "latency", "reuse_pmco", "has_sidechain")
    ID_FIELD_NUMBER: _ClassVar[int]
    CPU_PERCENT_FIELD_NUMBER: _ClassVar[int]
    DM_HEAP_BYTES_FIELD_NUMBER: _ClassVar[int]
    PM_HEAP_BYTES_FIELD_NUMBER: _ClassVar[int]
    SD_HEAP_BYTES_FIELD_NUMBER: _ClassVar[int]
    DMDA_BYTES_FIELD_NUMBER: _ClassVar[int]
    PMDA_BYTES_FIELD_NUMBER: _ClassVar[int]
    PMCO_BYTES_FIELD_NUMBER: _ClassVar[int]
    EDMA_PERCENT_FIELD_NUMBER: _ClassVar[int]
    SINGLETONS_FIELD_NUMBER: _ClassVar[int]
    LATENCY_FIELD_NUMBER: _ClassVar[int]
    REUSE_PMCO_FIELD_NUMBER: _ClassVar[int]
    HAS_SIDECHAIN_FIELD_NUMBER: _ClassVar[int]
    id: int
    cpu_percent: float
    dm_heap_bytes: int
    pm_heap_bytes: int
    sd_heap_bytes: int
    dmda_bytes: int
    pmda_bytes: int
    pmco_bytes: int
    edma_percent: float
    singletons: int
    latency: int
    reuse_pmco: bool
    has_sidechain: bool
    def __init__(self, id: _Optional[int] = ..., cpu_percent: _Optional[float] = ..., dm_heap_bytes: _Optional[int] = ..., pm_heap_bytes: _Optional[int] = ..., sd_heap_bytes: _Optional[int] = ..., dmda_bytes: _Optional[int] = ..., pmda_bytes: _Optional[int] = ..., pmco_bytes: _Optional[int] = ..., edma_percent: _Optional[float] = ..., singletons: _Optional[int] = ..., latency: _Optional[int] = ..., reuse_pmco: _Optional[bool] = ..., has_sidechain: _Optional[bool] = ...) -> None: ...

class ModuleStatsSizeRelationPair(_message.Message):
    __slots__ = ("smaller_models", "larger_models")
    SMALLER_MODELS_FIELD_NUMBER: _ClassVar[int]
    LARGER_MODELS_FIELD_NUMBER: _ClassVar[int]
    smaller_models: _containers.RepeatedScalarFieldContainer[int]
    larger_models: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, smaller_models: _Optional[_Iterable[int]] = ..., larger_models: _Optional[_Iterable[int]] = ...) -> None: ...

class ModuleStatsSizeRelation(_message.Message):
    __slots__ = ("id", "relations")
    ID_FIELD_NUMBER: _ClassVar[int]
    RELATIONS_FIELD_NUMBER: _ClassVar[int]
    id: int
    relations: ModuleStatsSizeRelationPair
    def __init__(self, id: _Optional[int] = ..., relations: _Optional[_Union[ModuleStatsSizeRelationPair, _Mapping]] = ...) -> None: ...

class ModuleStatsValidModelId(_message.Message):
    __slots__ = ("id", "valid")
    ID_FIELD_NUMBER: _ClassVar[int]
    VALID_FIELD_NUMBER: _ClassVar[int]
    id: int
    valid: bool
    def __init__(self, id: _Optional[int] = ..., valid: _Optional[bool] = ...) -> None: ...

class ModuleStatsMessage(_message.Message):
    __slots__ = ("action", "stats", "size_relations", "valid_id", "core_stats", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    STATS_FIELD_NUMBER: _ClassVar[int]
    SIZE_RELATIONS_FIELD_NUMBER: _ClassVar[int]
    VALID_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_STATS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    stats: _containers.RepeatedCompositeFieldContainer[ModuleStatsItem]
    size_relations: _containers.RepeatedCompositeFieldContainer[ModuleStatsSizeRelation]
    valid_id: _containers.RepeatedCompositeFieldContainer[ModuleStatsValidModelId]
    core_stats: _containers.RepeatedCompositeFieldContainer[ModuleStatsItem]
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., stats: _Optional[_Iterable[_Union[ModuleStatsItem, _Mapping]]] = ..., size_relations: _Optional[_Iterable[_Union[ModuleStatsSizeRelation, _Mapping]]] = ..., valid_id: _Optional[_Iterable[_Union[ModuleStatsValidModelId, _Mapping]]] = ..., core_stats: _Optional[_Iterable[_Union[ModuleStatsItem, _Mapping]]] = ..., request_id: _Optional[int] = ...) -> None: ...

class NeuralCaptureParameter(_message.Message):
    __slots__ = ("index", "value")
    INDEX_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    index: int
    value: float
    def __init__(self, index: _Optional[int] = ..., value: _Optional[float] = ...) -> None: ...

class NeuralCaptureSaveInfo(_message.Message):
    __slots__ = ("name", "device", "instrument")
    NAME_FIELD_NUMBER: _ClassVar[int]
    DEVICE_FIELD_NUMBER: _ClassVar[int]
    INSTRUMENT_FIELD_NUMBER: _ClassVar[int]
    name: str
    device: int
    instrument: int
    def __init__(self, name: _Optional[str] = ..., device: _Optional[int] = ..., instrument: _Optional[int] = ...) -> None: ...

class NeuralCaptureMessage(_message.Message):
    __slots__ = ("action", "parameters", "request_id", "try_to_show_dialog", "show_dialog_fail_reason", "show_dialog", "state", "progress", "toggle_ab_model", "save_info", "error_id", "model_ab_bypass", "model_ab")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    PARAMETERS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    TRY_TO_SHOW_DIALOG_FIELD_NUMBER: _ClassVar[int]
    SHOW_DIALOG_FAIL_REASON_FIELD_NUMBER: _ClassVar[int]
    SHOW_DIALOG_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    PROGRESS_FIELD_NUMBER: _ClassVar[int]
    TOGGLE_AB_MODEL_FIELD_NUMBER: _ClassVar[int]
    SAVE_INFO_FIELD_NUMBER: _ClassVar[int]
    ERROR_ID_FIELD_NUMBER: _ClassVar[int]
    MODEL_AB_BYPASS_FIELD_NUMBER: _ClassVar[int]
    MODEL_AB_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    parameters: _containers.RepeatedCompositeFieldContainer[NeuralCaptureParameter]
    request_id: int
    try_to_show_dialog: bool
    show_dialog_fail_reason: str
    show_dialog: bool
    state: int
    progress: int
    toggle_ab_model: bool
    save_info: NeuralCaptureSaveInfo
    error_id: int
    model_ab_bypass: bool
    model_ab: _Preset_pb2.Model
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., parameters: _Optional[_Iterable[_Union[NeuralCaptureParameter, _Mapping]]] = ..., request_id: _Optional[int] = ..., try_to_show_dialog: _Optional[bool] = ..., show_dialog_fail_reason: _Optional[str] = ..., show_dialog: _Optional[bool] = ..., state: _Optional[int] = ..., progress: _Optional[int] = ..., toggle_ab_model: _Optional[bool] = ..., save_info: _Optional[_Union[NeuralCaptureSaveInfo, _Mapping]] = ..., error_id: _Optional[int] = ..., model_ab_bypass: _Optional[bool] = ..., model_ab: _Optional[_Union[_Preset_pb2.Model, _Mapping]] = ...) -> None: ...

class GridModelMeterMessage(_message.Message):
    __slots__ = ("action", "request_id", "row", "column")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    ROW_FIELD_NUMBER: _ClassVar[int]
    COLUMN_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    row: int
    column: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., row: _Optional[int] = ..., column: _Optional[int] = ...) -> None: ...

class GlobalEQParameter(_message.Message):
    __slots__ = ("parameter_index", "value")
    PARAMETER_INDEX_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    parameter_index: int
    value: float
    def __init__(self, parameter_index: _Optional[int] = ..., value: _Optional[float] = ...) -> None: ...

class GlobalEQMessage(_message.Message):
    __slots__ = ("action", "parameters", "request_id", "bypassed", "has_user_defaults", "default_parameter_action")
    class DefaultParameterAction(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        RESET_TO_FACTORY: _ClassVar[GlobalEQMessage.DefaultParameterAction]
        RESET_TO_USER: _ClassVar[GlobalEQMessage.DefaultParameterAction]
        SET: _ClassVar[GlobalEQMessage.DefaultParameterAction]
    RESET_TO_FACTORY: GlobalEQMessage.DefaultParameterAction
    RESET_TO_USER: GlobalEQMessage.DefaultParameterAction
    SET: GlobalEQMessage.DefaultParameterAction
    ACTION_FIELD_NUMBER: _ClassVar[int]
    PARAMETERS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    BYPASSED_FIELD_NUMBER: _ClassVar[int]
    HAS_USER_DEFAULTS_FIELD_NUMBER: _ClassVar[int]
    DEFAULT_PARAMETER_ACTION_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    parameters: _containers.RepeatedCompositeFieldContainer[GlobalEQParameter]
    request_id: int
    bypassed: bool
    has_user_defaults: bool
    default_parameter_action: GlobalEQMessage.DefaultParameterAction
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., parameters: _Optional[_Iterable[_Union[GlobalEQParameter, _Mapping]]] = ..., request_id: _Optional[int] = ..., bypassed: _Optional[bool] = ..., has_user_defaults: _Optional[bool] = ..., default_parameter_action: _Optional[_Union[GlobalEQMessage.DefaultParameterAction, str]] = ...) -> None: ...

class RecentSearchesMessage(_message.Message):
    __slots__ = ("action", "searches", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    SEARCHES_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    searches: _containers.RepeatedScalarFieldContainer[str]
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., searches: _Optional[_Iterable[str]] = ..., request_id: _Optional[int] = ...) -> None: ...

class LocalBackupMessage(_message.Message):
    __slots__ = ("action", "request_id", "backup_json", "can_apply_backup", "applied_backup", "is_last_chunk")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    BACKUP_JSON_FIELD_NUMBER: _ClassVar[int]
    CAN_APPLY_BACKUP_FIELD_NUMBER: _ClassVar[int]
    APPLIED_BACKUP_FIELD_NUMBER: _ClassVar[int]
    IS_LAST_CHUNK_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    backup_json: str
    can_apply_backup: bool
    applied_backup: bool
    is_last_chunk: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., backup_json: _Optional[str] = ..., can_apply_backup: _Optional[bool] = ..., applied_backup: _Optional[bool] = ..., is_last_chunk: _Optional[bool] = ...) -> None: ...

class CloudBackupItem(_message.Message):
    __slots__ = ("user_id", "client_type", "client_version", "name", "timestamp", "access_url", "key", "download_timestamp")
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    CLIENT_TYPE_FIELD_NUMBER: _ClassVar[int]
    CLIENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    ACCESS_URL_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    DOWNLOAD_TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    user_id: str
    client_type: str
    client_version: str
    name: str
    timestamp: str
    access_url: str
    key: str
    download_timestamp: str
    def __init__(self, user_id: _Optional[str] = ..., client_type: _Optional[str] = ..., client_version: _Optional[str] = ..., name: _Optional[str] = ..., timestamp: _Optional[str] = ..., access_url: _Optional[str] = ..., key: _Optional[str] = ..., download_timestamp: _Optional[str] = ...) -> None: ...

class CloudBackupErrorCode(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        BACKUP_OPERATION_IN_PROGRESS: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_CREATION_FAILED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_CREATION_SUCCEDED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_UPDATE_FAILED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_UPDATE_NOT_FOUND: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_UPDATE_SUCCEDED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_RENAME_FAILED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_RENAME_NOT_FOUND: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_RENAME_SUCCEDED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_DOWNLOAD_FAILED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_DOWNLOAD_NOT_FOUND: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_DOWNLOAD_SUCCEDED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_DELETE_FAILED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_DELETE_NOT_FOUND: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_DELETE_SUCCEDED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_LISTING_FAILED: _ClassVar[CloudBackupErrorCode.Enum]
        BACKUP_LISTING_SUCCEDED: _ClassVar[CloudBackupErrorCode.Enum]
        NOT_CONNECTED_OR_LOGGED_IN: _ClassVar[CloudBackupErrorCode.Enum]
        GRID_NOT_VISIBLE: _ClassVar[CloudBackupErrorCode.Enum]
    BACKUP_OPERATION_IN_PROGRESS: CloudBackupErrorCode.Enum
    BACKUP_CREATION_FAILED: CloudBackupErrorCode.Enum
    BACKUP_CREATION_SUCCEDED: CloudBackupErrorCode.Enum
    BACKUP_UPDATE_FAILED: CloudBackupErrorCode.Enum
    BACKUP_UPDATE_NOT_FOUND: CloudBackupErrorCode.Enum
    BACKUP_UPDATE_SUCCEDED: CloudBackupErrorCode.Enum
    BACKUP_RENAME_FAILED: CloudBackupErrorCode.Enum
    BACKUP_RENAME_NOT_FOUND: CloudBackupErrorCode.Enum
    BACKUP_RENAME_SUCCEDED: CloudBackupErrorCode.Enum
    BACKUP_DOWNLOAD_FAILED: CloudBackupErrorCode.Enum
    BACKUP_DOWNLOAD_NOT_FOUND: CloudBackupErrorCode.Enum
    BACKUP_DOWNLOAD_SUCCEDED: CloudBackupErrorCode.Enum
    BACKUP_DELETE_FAILED: CloudBackupErrorCode.Enum
    BACKUP_DELETE_NOT_FOUND: CloudBackupErrorCode.Enum
    BACKUP_DELETE_SUCCEDED: CloudBackupErrorCode.Enum
    BACKUP_LISTING_FAILED: CloudBackupErrorCode.Enum
    BACKUP_LISTING_SUCCEDED: CloudBackupErrorCode.Enum
    NOT_CONNECTED_OR_LOGGED_IN: CloudBackupErrorCode.Enum
    GRID_NOT_VISIBLE: CloudBackupErrorCode.Enum
    def __init__(self) -> None: ...

class CloudBackupMessage(_message.Message):
    __slots__ = ("action", "backups", "request_id", "error_code", "cloud_error_code", "installation_progress", "is_busy")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    BACKUPS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    CLOUD_ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    INSTALLATION_PROGRESS_FIELD_NUMBER: _ClassVar[int]
    IS_BUSY_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    backups: _containers.RepeatedCompositeFieldContainer[CloudBackupItem]
    request_id: int
    error_code: CloudBackupErrorCode.Enum
    cloud_error_code: int
    installation_progress: int
    is_busy: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., backups: _Optional[_Iterable[_Union[CloudBackupItem, _Mapping]]] = ..., request_id: _Optional[int] = ..., error_code: _Optional[_Union[CloudBackupErrorCode.Enum, str]] = ..., cloud_error_code: _Optional[int] = ..., installation_progress: _Optional[int] = ..., is_busy: _Optional[bool] = ...) -> None: ...

class CompilerInhibitedModulesMessage(_message.Message):
    __slots__ = ("action", "request_id", "global_gate", "global_eq")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_GATE_FIELD_NUMBER: _ClassVar[int]
    GLOBAL_EQ_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    global_gate: bool
    global_eq: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., global_gate: _Optional[bool] = ..., global_eq: _Optional[bool] = ...) -> None: ...

class SystemTimeSyncMessage(_message.Message):
    __slots__ = ("action", "ms_since_epoch", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    MS_SINCE_EPOCH_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    ms_since_epoch: int
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., ms_since_epoch: _Optional[int] = ..., request_id: _Optional[int] = ...) -> None: ...

class LogsMessage(_message.Message):
    __slots__ = ("action", "request_id", "correlation_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    correlation_id: str
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., correlation_id: _Optional[str] = ...) -> None: ...

class ProcessDownloadsQueueMessage(_message.Message):
    __slots__ = ("action", "request_id", "type")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    type: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., type: _Optional[int] = ...) -> None: ...

class CloudTransferStateItem(_message.Message):
    __slots__ = ("id", "state")
    class State(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        NOT_DOWNLOADED: _ClassVar[CloudTransferStateItem.State]
        DOWNLOADING: _ClassVar[CloudTransferStateItem.State]
        DOWNLOADED: _ClassVar[CloudTransferStateItem.State]
        NOT_UPLOADED: _ClassVar[CloudTransferStateItem.State]
        UPLOADING: _ClassVar[CloudTransferStateItem.State]
        UPLOADED: _ClassVar[CloudTransferStateItem.State]
    NOT_DOWNLOADED: CloudTransferStateItem.State
    DOWNLOADING: CloudTransferStateItem.State
    DOWNLOADED: CloudTransferStateItem.State
    NOT_UPLOADED: CloudTransferStateItem.State
    UPLOADING: CloudTransferStateItem.State
    UPLOADED: CloudTransferStateItem.State
    ID_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    id: str
    state: CloudTransferStateItem.State
    def __init__(self, id: _Optional[str] = ..., state: _Optional[_Union[CloudTransferStateItem.State, str]] = ...) -> None: ...

class CloudTransferState(_message.Message):
    __slots__ = ("items",)
    ITEMS_FIELD_NUMBER: _ClassVar[int]
    items: _containers.RepeatedCompositeFieldContainer[CloudTransferStateItem]
    def __init__(self, items: _Optional[_Iterable[_Union[CloudTransferStateItem, _Mapping]]] = ...) -> None: ...

class CloudProductMessage(_message.Message):
    __slots__ = ("action", "to_indices", "product_keys", "request_id", "type", "from_folder", "to_folder", "cloud_transfer_state")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    TO_INDICES_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_KEYS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    FROM_FOLDER_FIELD_NUMBER: _ClassVar[int]
    TO_FOLDER_FIELD_NUMBER: _ClassVar[int]
    CLOUD_TRANSFER_STATE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    to_indices: _containers.RepeatedScalarFieldContainer[int]
    product_keys: _containers.RepeatedScalarFieldContainer[str]
    request_id: int
    type: int
    from_folder: str
    to_folder: str
    cloud_transfer_state: CloudTransferState
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., to_indices: _Optional[_Iterable[int]] = ..., product_keys: _Optional[_Iterable[str]] = ..., request_id: _Optional[int] = ..., type: _Optional[int] = ..., from_folder: _Optional[str] = ..., to_folder: _Optional[str] = ..., cloud_transfer_state: _Optional[_Union[CloudTransferState, _Mapping]] = ...) -> None: ...

class ConfirmationAction(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        OK: _ClassVar[ConfirmationAction.Enum]
        CANCEL: _ClassVar[ConfirmationAction.Enum]
    OK: ConfirmationAction.Enum
    CANCEL: ConfirmationAction.Enum
    def __init__(self) -> None: ...

class ConfirmationMessage(_message.Message):
    __slots__ = ("confirmation_id", "actions", "request_id", "title", "msg", "response", "ok_title", "cancel_title")
    CONFIRMATION_ID_FIELD_NUMBER: _ClassVar[int]
    ACTIONS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    TITLE_FIELD_NUMBER: _ClassVar[int]
    MSG_FIELD_NUMBER: _ClassVar[int]
    RESPONSE_FIELD_NUMBER: _ClassVar[int]
    OK_TITLE_FIELD_NUMBER: _ClassVar[int]
    CANCEL_TITLE_FIELD_NUMBER: _ClassVar[int]
    confirmation_id: int
    actions: _containers.RepeatedScalarFieldContainer[ConfirmationAction.Enum]
    request_id: int
    title: str
    msg: str
    response: ConfirmationAction.Enum
    ok_title: str
    cancel_title: str
    def __init__(self, confirmation_id: _Optional[int] = ..., actions: _Optional[_Iterable[_Union[ConfirmationAction.Enum, str]]] = ..., request_id: _Optional[int] = ..., title: _Optional[str] = ..., msg: _Optional[str] = ..., response: _Optional[_Union[ConfirmationAction.Enum, str]] = ..., ok_title: _Optional[str] = ..., cancel_title: _Optional[str] = ...) -> None: ...

class SceneColorMessage(_message.Message):
    __slots__ = ("action", "index", "color", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    INDEX_FIELD_NUMBER: _ClassVar[int]
    COLOR_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    index: int
    color: int
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., index: _Optional[int] = ..., color: _Optional[int] = ..., request_id: _Optional[int] = ...) -> None: ...

class ConnectionMessage(_message.Message):
    __slots__ = ("request_id", "connected")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    CONNECTED_FIELD_NUMBER: _ClassVar[int]
    request_id: int
    connected: bool
    def __init__(self, request_id: _Optional[int] = ..., connected: _Optional[bool] = ...) -> None: ...

class NewModelsMessage(_message.Message):
    __slots__ = ("action", "models", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    MODELS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    models: _containers.RepeatedScalarFieldContainer[int]
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., models: _Optional[_Iterable[int]] = ..., request_id: _Optional[int] = ...) -> None: ...

class ModelRepoMessage(_message.Message):
    __slots__ = ("action", "request_id", "model_repo_payload")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    MODEL_REPO_PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    model_repo_payload: bytes
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., model_repo_payload: _Optional[bytes] = ...) -> None: ...

class ResetCommsBuffersMessage(_message.Message):
    __slots__ = ("request_id", "session_id")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    request_id: int
    session_id: str
    def __init__(self, request_id: _Optional[int] = ..., session_id: _Optional[str] = ...) -> None: ...

class LicenseItem(_message.Message):
    __slots__ = ("plugin_id", "id", "name", "license_type", "expiration_date")
    PLUGIN_ID_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    LICENSE_TYPE_FIELD_NUMBER: _ClassVar[int]
    EXPIRATION_DATE_FIELD_NUMBER: _ClassVar[int]
    plugin_id: int
    id: str
    name: str
    license_type: str
    expiration_date: str
    def __init__(self, plugin_id: _Optional[int] = ..., id: _Optional[str] = ..., name: _Optional[str] = ..., license_type: _Optional[str] = ..., expiration_date: _Optional[str] = ...) -> None: ...

class LicenseMessage(_message.Message):
    __slots__ = ("action", "licenses", "new_plugin_ids", "supported_plugin_ids", "request_id", "is_enabled", "is_deactivated", "update_status")
    class LicenseUpdateStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        IDLE: _ClassVar[LicenseMessage.LicenseUpdateStatus]
        UPDATING: _ClassVar[LicenseMessage.LicenseUpdateStatus]
        FAILED: _ClassVar[LicenseMessage.LicenseUpdateStatus]
    IDLE: LicenseMessage.LicenseUpdateStatus
    UPDATING: LicenseMessage.LicenseUpdateStatus
    FAILED: LicenseMessage.LicenseUpdateStatus
    ACTION_FIELD_NUMBER: _ClassVar[int]
    LICENSES_FIELD_NUMBER: _ClassVar[int]
    NEW_PLUGIN_IDS_FIELD_NUMBER: _ClassVar[int]
    SUPPORTED_PLUGIN_IDS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    IS_ENABLED_FIELD_NUMBER: _ClassVar[int]
    IS_DEACTIVATED_FIELD_NUMBER: _ClassVar[int]
    UPDATE_STATUS_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    licenses: _containers.RepeatedCompositeFieldContainer[LicenseItem]
    new_plugin_ids: _containers.RepeatedScalarFieldContainer[int]
    supported_plugin_ids: _containers.RepeatedScalarFieldContainer[int]
    request_id: int
    is_enabled: bool
    is_deactivated: bool
    update_status: LicenseMessage.LicenseUpdateStatus
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., licenses: _Optional[_Iterable[_Union[LicenseItem, _Mapping]]] = ..., new_plugin_ids: _Optional[_Iterable[int]] = ..., supported_plugin_ids: _Optional[_Iterable[int]] = ..., request_id: _Optional[int] = ..., is_enabled: _Optional[bool] = ..., is_deactivated: _Optional[bool] = ..., update_status: _Optional[_Union[LicenseMessage.LicenseUpdateStatus, str]] = ...) -> None: ...

class SuspendConnectionMessage(_message.Message):
    __slots__ = ("request_id", "suspend", "reason")
    class Reason(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        BACKUP: _ClassVar[SuspendConnectionMessage.Reason]
        FACTORY_RESET: _ClassVar[SuspendConnectionMessage.Reason]
        SETTINGS_RESET: _ClassVar[SuspendConnectionMessage.Reason]
    BACKUP: SuspendConnectionMessage.Reason
    FACTORY_RESET: SuspendConnectionMessage.Reason
    SETTINGS_RESET: SuspendConnectionMessage.Reason
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    SUSPEND_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    request_id: int
    suspend: bool
    reason: SuspendConnectionMessage.Reason
    def __init__(self, request_id: _Optional[int] = ..., suspend: _Optional[bool] = ..., reason: _Optional[_Union[SuspendConnectionMessage.Reason, str]] = ...) -> None: ...

class GigViewButtonMessage(_message.Message):
    __slots__ = ("action", "button_index", "pressed", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    BUTTON_INDEX_FIELD_NUMBER: _ClassVar[int]
    PRESSED_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    button_index: int
    pressed: bool
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., button_index: _Optional[int] = ..., pressed: _Optional[bool] = ..., request_id: _Optional[int] = ...) -> None: ...

class PinnedModelsMessage(_message.Message):
    __slots__ = ("action", "models", "captures", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    MODELS_FIELD_NUMBER: _ClassVar[int]
    CAPTURES_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    models: _containers.RepeatedScalarFieldContainer[int]
    captures: _containers.RepeatedScalarFieldContainer[str]
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., models: _Optional[_Iterable[int]] = ..., captures: _Optional[_Iterable[str]] = ..., request_id: _Optional[int] = ...) -> None: ...

class GenericErrorMessage(_message.Message):
    __slots__ = ("request_id", "error_code")
    class ErrorCode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        VERSION_IS_NEWER: _ClassVar[GenericErrorMessage.ErrorCode]
        VERSION_IS_OLDER: _ClassVar[GenericErrorMessage.ErrorCode]
        CLOUD_LOGIN_FAILED: _ClassVar[GenericErrorMessage.ErrorCode]
        EXCESS_DOWNLOADS_PRESETS_WARNING_TRIGGERED: _ClassVar[GenericErrorMessage.ErrorCode]
        EXCESS_DOWNLOADS_CAPTURES_WARNING_TRIGGERED: _ClassVar[GenericErrorMessage.ErrorCode]
    VERSION_IS_NEWER: GenericErrorMessage.ErrorCode
    VERSION_IS_OLDER: GenericErrorMessage.ErrorCode
    CLOUD_LOGIN_FAILED: GenericErrorMessage.ErrorCode
    EXCESS_DOWNLOADS_PRESETS_WARNING_TRIGGERED: GenericErrorMessage.ErrorCode
    EXCESS_DOWNLOADS_CAPTURES_WARNING_TRIGGERED: GenericErrorMessage.ErrorCode
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    request_id: int
    error_code: GenericErrorMessage.ErrorCode
    def __init__(self, request_id: _Optional[int] = ..., error_code: _Optional[_Union[GenericErrorMessage.ErrorCode, str]] = ...) -> None: ...

class PresetSpeedTestMessage(_message.Message):
    __slots__ = ("action", "request_id", "setlist_name", "num_laps", "randomize", "csv_file")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    SETLIST_NAME_FIELD_NUMBER: _ClassVar[int]
    NUM_LAPS_FIELD_NUMBER: _ClassVar[int]
    RANDOMIZE_FIELD_NUMBER: _ClassVar[int]
    CSV_FILE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    setlist_name: str
    num_laps: int
    randomize: bool
    csv_file: str
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., setlist_name: _Optional[str] = ..., num_laps: _Optional[int] = ..., randomize: _Optional[bool] = ..., csv_file: _Optional[str] = ...) -> None: ...

class UpdaterForwardRequestType(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        CHECK: _ClassVar[UpdaterForwardRequestType.Enum]
        DOWNLOAD_CHANGELOG: _ClassVar[UpdaterForwardRequestType.Enum]
        DOWNLOAD_UPDATE_HEADER: _ClassVar[UpdaterForwardRequestType.Enum]
        DOWNLOAD_UPDATE: _ClassVar[UpdaterForwardRequestType.Enum]
    CHECK: UpdaterForwardRequestType.Enum
    DOWNLOAD_CHANGELOG: UpdaterForwardRequestType.Enum
    DOWNLOAD_UPDATE_HEADER: UpdaterForwardRequestType.Enum
    DOWNLOAD_UPDATE: UpdaterForwardRequestType.Enum
    def __init__(self) -> None: ...

class UpdaterForwardRequest(_message.Message):
    __slots__ = ("type", "url", "timeout", "headers", "payload")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    URL_FIELD_NUMBER: _ClassVar[int]
    TIMEOUT_FIELD_NUMBER: _ClassVar[int]
    HEADERS_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    type: UpdaterForwardRequestType.Enum
    url: str
    timeout: int
    headers: _containers.RepeatedCompositeFieldContainer[ProductForwardHeaderPair]
    payload: str
    def __init__(self, type: _Optional[_Union[UpdaterForwardRequestType.Enum, str]] = ..., url: _Optional[str] = ..., timeout: _Optional[int] = ..., headers: _Optional[_Iterable[_Union[ProductForwardHeaderPair, _Mapping]]] = ..., payload: _Optional[str] = ...) -> None: ...

class UpdaterForwardResponse(_message.Message):
    __slots__ = ("payload", "is_last_chunk", "error_code")
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    IS_LAST_CHUNK_FIELD_NUMBER: _ClassVar[int]
    ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    payload: bytes
    is_last_chunk: bool
    error_code: int
    def __init__(self, payload: _Optional[bytes] = ..., is_last_chunk: _Optional[bool] = ..., error_code: _Optional[int] = ...) -> None: ...

class UpdaterForwardMessage(_message.Message):
    __slots__ = ("action", "updater_request_id", "request_id", "request", "response")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    UPDATER_REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    RESPONSE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    updater_request_id: int
    request_id: int
    request: UpdaterForwardRequest
    response: UpdaterForwardResponse
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., updater_request_id: _Optional[int] = ..., request_id: _Optional[int] = ..., request: _Optional[_Union[UpdaterForwardRequest, _Mapping]] = ..., response: _Optional[_Union[UpdaterForwardResponse, _Mapping]] = ...) -> None: ...

class UpdaterCommand(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        CHECK: _ClassVar[UpdaterCommand.Enum]
        CHECK_AND_DOWNLOAD: _ClassVar[UpdaterCommand.Enum]
        INSTALL: _ClassVar[UpdaterCommand.Enum]
        RESTART_DOWNLOAD_VIA_CONTROL: _ClassVar[UpdaterCommand.Enum]
        CANCEL_DOWNLOAD: _ClassVar[UpdaterCommand.Enum]
    CHECK: UpdaterCommand.Enum
    CHECK_AND_DOWNLOAD: UpdaterCommand.Enum
    INSTALL: UpdaterCommand.Enum
    RESTART_DOWNLOAD_VIA_CONTROL: UpdaterCommand.Enum
    CANCEL_DOWNLOAD: UpdaterCommand.Enum
    def __init__(self) -> None: ...

class UpdaterStatus(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        NONE: _ClassVar[UpdaterStatus.Enum]
        NEW_VERSION_AVAILABLE_TO_DOWNLOAD: _ClassVar[UpdaterStatus.Enum]
        NEW_VERSION_DOWNLOADED: _ClassVar[UpdaterStatus.Enum]
        NO_NEW_VERSION_AVAILABLE: _ClassVar[UpdaterStatus.Enum]
    NONE: UpdaterStatus.Enum
    NEW_VERSION_AVAILABLE_TO_DOWNLOAD: UpdaterStatus.Enum
    NEW_VERSION_DOWNLOADED: UpdaterStatus.Enum
    NO_NEW_VERSION_AVAILABLE: UpdaterStatus.Enum
    def __init__(self) -> None: ...

class UpdaterState(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        IDLE: _ClassVar[UpdaterState.Enum]
        REQUESTING_DATA: _ClassVar[UpdaterState.Enum]
        DOWNLOADING_DATA: _ClassVar[UpdaterState.Enum]
        UPDATING: _ClassVar[UpdaterState.Enum]
        REBOOT: _ClassVar[UpdaterState.Enum]
        FAILED: _ClassVar[UpdaterState.Enum]
    IDLE: UpdaterState.Enum
    REQUESTING_DATA: UpdaterState.Enum
    DOWNLOADING_DATA: UpdaterState.Enum
    UPDATING: UpdaterState.Enum
    REBOOT: UpdaterState.Enum
    FAILED: UpdaterState.Enum
    def __init__(self) -> None: ...

class UpdaterMessage(_message.Message):
    __slots__ = ("action", "request_id", "command", "status", "state", "new_version_id", "changelog", "download_progress", "installation_progress")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    COMMAND_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    NEW_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    CHANGELOG_FIELD_NUMBER: _ClassVar[int]
    DOWNLOAD_PROGRESS_FIELD_NUMBER: _ClassVar[int]
    INSTALLATION_PROGRESS_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    command: UpdaterCommand.Enum
    status: UpdaterStatus.Enum
    state: UpdaterState.Enum
    new_version_id: str
    changelog: str
    download_progress: float
    installation_progress: float
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., command: _Optional[_Union[UpdaterCommand.Enum, str]] = ..., status: _Optional[_Union[UpdaterStatus.Enum, str]] = ..., state: _Optional[_Union[UpdaterState.Enum, str]] = ..., new_version_id: _Optional[str] = ..., changelog: _Optional[str] = ..., download_progress: _Optional[float] = ..., installation_progress: _Optional[float] = ...) -> None: ...

class GainCalParameter(_message.Message):
    __slots__ = ("index", "gain_db")
    class GainCalibrationOutput(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        OUT_1_GAIN: _ClassVar[GainCalParameter.GainCalibrationOutput]
        OUT_2_GAIN: _ClassVar[GainCalParameter.GainCalibrationOutput]
        OUT_3_GAIN: _ClassVar[GainCalParameter.GainCalibrationOutput]
        OUT_4_GAIN: _ClassVar[GainCalParameter.GainCalibrationOutput]
        SEND_1: _ClassVar[GainCalParameter.GainCalibrationOutput]
        SEND_2: _ClassVar[GainCalParameter.GainCalibrationOutput]
        HP_L_GAIN: _ClassVar[GainCalParameter.GainCalibrationOutput]
        HP_R_GAIN: _ClassVar[GainCalParameter.GainCalibrationOutput]
    OUT_1_GAIN: GainCalParameter.GainCalibrationOutput
    OUT_2_GAIN: GainCalParameter.GainCalibrationOutput
    OUT_3_GAIN: GainCalParameter.GainCalibrationOutput
    OUT_4_GAIN: GainCalParameter.GainCalibrationOutput
    SEND_1: GainCalParameter.GainCalibrationOutput
    SEND_2: GainCalParameter.GainCalibrationOutput
    HP_L_GAIN: GainCalParameter.GainCalibrationOutput
    HP_R_GAIN: GainCalParameter.GainCalibrationOutput
    INDEX_FIELD_NUMBER: _ClassVar[int]
    GAIN_DB_FIELD_NUMBER: _ClassVar[int]
    index: GainCalParameter.GainCalibrationOutput
    gain_db: float
    def __init__(self, index: _Optional[_Union[GainCalParameter.GainCalibrationOutput, str]] = ..., gain_db: _Optional[float] = ...) -> None: ...

class GainCalInputPortParameter(_message.Message):
    __slots__ = ("port_id", "level")
    class InputPortId(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        EMPTY: _ClassVar[GainCalInputPortParameter.InputPortId]
        INPUT_1: _ClassVar[GainCalInputPortParameter.InputPortId]
        INPUT_2: _ClassVar[GainCalInputPortParameter.InputPortId]
        INPUT_1_2: _ClassVar[GainCalInputPortParameter.InputPortId]
        RETURN_1: _ClassVar[GainCalInputPortParameter.InputPortId]
        RETURN_2: _ClassVar[GainCalInputPortParameter.InputPortId]
        RETURN_1_2: _ClassVar[GainCalInputPortParameter.InputPortId]
        PREV_ROW: _ClassVar[GainCalInputPortParameter.InputPortId]
        USB_IN_5: _ClassVar[GainCalInputPortParameter.InputPortId]
        USB_IN_6: _ClassVar[GainCalInputPortParameter.InputPortId]
        USB_IN_7: _ClassVar[GainCalInputPortParameter.InputPortId]
        USB_IN_8: _ClassVar[GainCalInputPortParameter.InputPortId]
        USB_IN_5_6: _ClassVar[GainCalInputPortParameter.InputPortId]
        USB_IN_7_8: _ClassVar[GainCalInputPortParameter.InputPortId]
        SIDECHAIN_BUFFER: _ClassVar[GainCalInputPortParameter.InputPortId]
        MAX_PORTS: _ClassVar[GainCalInputPortParameter.InputPortId]
    EMPTY: GainCalInputPortParameter.InputPortId
    INPUT_1: GainCalInputPortParameter.InputPortId
    INPUT_2: GainCalInputPortParameter.InputPortId
    INPUT_1_2: GainCalInputPortParameter.InputPortId
    RETURN_1: GainCalInputPortParameter.InputPortId
    RETURN_2: GainCalInputPortParameter.InputPortId
    RETURN_1_2: GainCalInputPortParameter.InputPortId
    PREV_ROW: GainCalInputPortParameter.InputPortId
    USB_IN_5: GainCalInputPortParameter.InputPortId
    USB_IN_6: GainCalInputPortParameter.InputPortId
    USB_IN_7: GainCalInputPortParameter.InputPortId
    USB_IN_8: GainCalInputPortParameter.InputPortId
    USB_IN_5_6: GainCalInputPortParameter.InputPortId
    USB_IN_7_8: GainCalInputPortParameter.InputPortId
    SIDECHAIN_BUFFER: GainCalInputPortParameter.InputPortId
    MAX_PORTS: GainCalInputPortParameter.InputPortId
    PORT_ID_FIELD_NUMBER: _ClassVar[int]
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    port_id: GainCalInputPortParameter.InputPortId
    level: float
    def __init__(self, port_id: _Optional[_Union[GainCalInputPortParameter.InputPortId, str]] = ..., level: _Optional[float] = ...) -> None: ...

class GainCalOutputPortParameter(_message.Message):
    __slots__ = ("port_id", "level")
    class OutputPortId(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        EMPTY: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        XLR_1_2: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        OUTPUT_3_4: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        SEND_1_2: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        XLR_1: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        XLR_2: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        OUTPUT_3: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        OUTPUT_4: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        SEND_1: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        SEND_2: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        USB_OUT_5: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        USB_OUT_6: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        USB_OUT_7: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        USB_OUT_8: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        USB_OUT_5_6: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        USB_OUT_7_8: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        NEXT_ROW_3: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        NEXT_ROW_4: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        NEXT_ROW_3_4: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        MULTIPLE_OUTS: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        USB_OUT_3: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        USB_OUT_4: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        USB_OUT_3_4: _ClassVar[GainCalOutputPortParameter.OutputPortId]
        MAX_PORTS: _ClassVar[GainCalOutputPortParameter.OutputPortId]
    EMPTY: GainCalOutputPortParameter.OutputPortId
    XLR_1_2: GainCalOutputPortParameter.OutputPortId
    OUTPUT_3_4: GainCalOutputPortParameter.OutputPortId
    SEND_1_2: GainCalOutputPortParameter.OutputPortId
    XLR_1: GainCalOutputPortParameter.OutputPortId
    XLR_2: GainCalOutputPortParameter.OutputPortId
    OUTPUT_3: GainCalOutputPortParameter.OutputPortId
    OUTPUT_4: GainCalOutputPortParameter.OutputPortId
    SEND_1: GainCalOutputPortParameter.OutputPortId
    SEND_2: GainCalOutputPortParameter.OutputPortId
    USB_OUT_5: GainCalOutputPortParameter.OutputPortId
    USB_OUT_6: GainCalOutputPortParameter.OutputPortId
    USB_OUT_7: GainCalOutputPortParameter.OutputPortId
    USB_OUT_8: GainCalOutputPortParameter.OutputPortId
    USB_OUT_5_6: GainCalOutputPortParameter.OutputPortId
    USB_OUT_7_8: GainCalOutputPortParameter.OutputPortId
    NEXT_ROW_3: GainCalOutputPortParameter.OutputPortId
    NEXT_ROW_4: GainCalOutputPortParameter.OutputPortId
    NEXT_ROW_3_4: GainCalOutputPortParameter.OutputPortId
    MULTIPLE_OUTS: GainCalOutputPortParameter.OutputPortId
    USB_OUT_3: GainCalOutputPortParameter.OutputPortId
    USB_OUT_4: GainCalOutputPortParameter.OutputPortId
    USB_OUT_3_4: GainCalOutputPortParameter.OutputPortId
    MAX_PORTS: GainCalOutputPortParameter.OutputPortId
    PORT_ID_FIELD_NUMBER: _ClassVar[int]
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    port_id: GainCalOutputPortParameter.OutputPortId
    level: float
    def __init__(self, port_id: _Optional[_Union[GainCalOutputPortParameter.OutputPortId, str]] = ..., level: _Optional[float] = ...) -> None: ...

class GainCalHeadphonesFeed(_message.Message):
    __slots__ = ("level", "output_port_id")
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_PORT_ID_FIELD_NUMBER: _ClassVar[int]
    level: float
    output_port_id: GainCalOutputPortParameter.OutputPortId
    def __init__(self, level: _Optional[float] = ..., output_port_id: _Optional[_Union[GainCalOutputPortParameter.OutputPortId, str]] = ...) -> None: ...

class GainCalHeadphonesParameter(_message.Message):
    __slots__ = ("level", "feed")
    LEVEL_FIELD_NUMBER: _ClassVar[int]
    FEED_FIELD_NUMBER: _ClassVar[int]
    level: float
    feed: GainCalHeadphonesFeed
    def __init__(self, level: _Optional[float] = ..., feed: _Optional[_Union[GainCalHeadphonesFeed, _Mapping]] = ...) -> None: ...

class GainCalibrationMessage(_message.Message):
    __slots__ = ("action", "gains", "in_port", "out_port", "hp_port", "request_id", "load_input_preset", "load_output_preset")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    GAINS_FIELD_NUMBER: _ClassVar[int]
    IN_PORT_FIELD_NUMBER: _ClassVar[int]
    OUT_PORT_FIELD_NUMBER: _ClassVar[int]
    HP_PORT_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    LOAD_INPUT_PRESET_FIELD_NUMBER: _ClassVar[int]
    LOAD_OUTPUT_PRESET_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    gains: _containers.RepeatedCompositeFieldContainer[GainCalParameter]
    in_port: _containers.RepeatedCompositeFieldContainer[GainCalInputPortParameter]
    out_port: _containers.RepeatedCompositeFieldContainer[GainCalOutputPortParameter]
    hp_port: _containers.RepeatedCompositeFieldContainer[GainCalHeadphonesParameter]
    request_id: int
    load_input_preset: bool
    load_output_preset: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., gains: _Optional[_Iterable[_Union[GainCalParameter, _Mapping]]] = ..., in_port: _Optional[_Iterable[_Union[GainCalInputPortParameter, _Mapping]]] = ..., out_port: _Optional[_Iterable[_Union[GainCalOutputPortParameter, _Mapping]]] = ..., hp_port: _Optional[_Iterable[_Union[GainCalHeadphonesParameter, _Mapping]]] = ..., request_id: _Optional[int] = ..., load_input_preset: _Optional[bool] = ..., load_output_preset: _Optional[bool] = ...) -> None: ...

class SerializationMessage(_message.Message):
    __slots__ = ("action", "request_id", "serial_number", "display_type", "result")
    class Result(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        SUCCESS: _ClassVar[SerializationMessage.Result]
        IS_SERIALIZED: _ClassVar[SerializationMessage.Result]
    SUCCESS: SerializationMessage.Result
    IS_SERIALIZED: SerializationMessage.Result
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    SERIAL_NUMBER_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_TYPE_FIELD_NUMBER: _ClassVar[int]
    RESULT_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    serial_number: str
    display_type: str
    result: SerializationMessage.Result
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., serial_number: _Optional[str] = ..., display_type: _Optional[str] = ..., result: _Optional[_Union[SerializationMessage.Result, str]] = ...) -> None: ...

class TestFarmTestState(_message.Message):
    __slots__ = ()
    class Enum(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        NONE: _ClassVar[TestFarmTestState.Enum]
        QUEUED: _ClassVar[TestFarmTestState.Enum]
        RUNNING: _ClassVar[TestFarmTestState.Enum]
        PASSED: _ClassVar[TestFarmTestState.Enum]
        FAILED: _ClassVar[TestFarmTestState.Enum]
        ABORTING: _ClassVar[TestFarmTestState.Enum]
        ABORTED: _ClassVar[TestFarmTestState.Enum]
    NONE: TestFarmTestState.Enum
    QUEUED: TestFarmTestState.Enum
    RUNNING: TestFarmTestState.Enum
    PASSED: TestFarmTestState.Enum
    FAILED: TestFarmTestState.Enum
    ABORTING: TestFarmTestState.Enum
    ABORTED: TestFarmTestState.Enum
    def __init__(self) -> None: ...

class TestFarmMessage(_message.Message):
    __slots__ = ("action", "test_id", "request_id", "state")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    TEST_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    test_id: str
    request_id: int
    state: TestFarmTestState.Enum
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., test_id: _Optional[str] = ..., request_id: _Optional[int] = ..., state: _Optional[_Union[TestFarmTestState.Enum, str]] = ...) -> None: ...

class NeuralCapture2Message(_message.Message):
    __slots__ = ("action", "parameters", "request_id", "state", "job_id", "save_info", "cabsim_bypass", "cabsim", "error_id", "error_string", "open_dialog", "start_from_scratch")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    PARAMETERS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    SAVE_INFO_FIELD_NUMBER: _ClassVar[int]
    CABSIM_BYPASS_FIELD_NUMBER: _ClassVar[int]
    CABSIM_FIELD_NUMBER: _ClassVar[int]
    ERROR_ID_FIELD_NUMBER: _ClassVar[int]
    ERROR_STRING_FIELD_NUMBER: _ClassVar[int]
    OPEN_DIALOG_FIELD_NUMBER: _ClassVar[int]
    START_FROM_SCRATCH_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    parameters: _containers.RepeatedCompositeFieldContainer[NeuralCaptureParameter]
    request_id: int
    state: int
    job_id: str
    save_info: NeuralCaptureSaveInfo
    cabsim_bypass: bool
    cabsim: _Preset_pb2.Model
    error_id: int
    error_string: str
    open_dialog: bool
    start_from_scratch: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., parameters: _Optional[_Iterable[_Union[NeuralCaptureParameter, _Mapping]]] = ..., request_id: _Optional[int] = ..., state: _Optional[int] = ..., job_id: _Optional[str] = ..., save_info: _Optional[_Union[NeuralCaptureSaveInfo, _Mapping]] = ..., cabsim_bypass: _Optional[bool] = ..., cabsim: _Optional[_Union[_Preset_pb2.Model, _Mapping]] = ..., error_id: _Optional[int] = ..., error_string: _Optional[str] = ..., open_dialog: _Optional[bool] = ..., start_from_scratch: _Optional[bool] = ...) -> None: ...

class ProductionTestMessage(_message.Message):
    __slots__ = ("action", "request_id", "led_color", "enable_tempo_led")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    LED_COLOR_FIELD_NUMBER: _ClassVar[int]
    ENABLE_TEMPO_LED_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    led_color: int
    enable_tempo_led: bool
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., led_color: _Optional[int] = ..., enable_tempo_led: _Optional[bool] = ...) -> None: ...

class LoadAutomatedTestPresetMessage(_message.Message):
    __slots__ = ("action", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ...) -> None: ...

class SetTestPresetInputOutputPortsMessage(_message.Message):
    __slots__ = ("action", "input_ports", "output_ports", "input_port_rows", "output_port_rows", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    INPUT_PORTS_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_PORTS_FIELD_NUMBER: _ClassVar[int]
    INPUT_PORT_ROWS_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_PORT_ROWS_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    input_ports: _containers.RepeatedScalarFieldContainer[GainCalInputPortParameter.InputPortId]
    output_ports: _containers.RepeatedScalarFieldContainer[GainCalOutputPortParameter.OutputPortId]
    input_port_rows: _containers.RepeatedScalarFieldContainer[int]
    output_port_rows: _containers.RepeatedScalarFieldContainer[int]
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., input_ports: _Optional[_Iterable[_Union[GainCalInputPortParameter.InputPortId, str]]] = ..., output_ports: _Optional[_Iterable[_Union[GainCalOutputPortParameter.OutputPortId, str]]] = ..., input_port_rows: _Optional[_Iterable[int]] = ..., output_port_rows: _Optional[_Iterable[int]] = ..., request_id: _Optional[int] = ...) -> None: ...

class SetTestPresetSplitMixPointsMessage(_message.Message):
    __slots__ = ("action", "split_mix_rows", "split_points", "mix_points", "hard_pan_mixer", "request_id")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    SPLIT_MIX_ROWS_FIELD_NUMBER: _ClassVar[int]
    SPLIT_POINTS_FIELD_NUMBER: _ClassVar[int]
    MIX_POINTS_FIELD_NUMBER: _ClassVar[int]
    HARD_PAN_MIXER_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    split_mix_rows: _containers.RepeatedScalarFieldContainer[int]
    split_points: _containers.RepeatedScalarFieldContainer[int]
    mix_points: _containers.RepeatedScalarFieldContainer[int]
    hard_pan_mixer: _containers.RepeatedScalarFieldContainer[bool]
    request_id: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., split_mix_rows: _Optional[_Iterable[int]] = ..., split_points: _Optional[_Iterable[int]] = ..., mix_points: _Optional[_Iterable[int]] = ..., hard_pan_mixer: _Optional[_Iterable[bool]] = ..., request_id: _Optional[int] = ...) -> None: ...

class GenerateTestPresetMessage(_message.Message):
    __slots__ = ("action", "request_id", "latency_test_mode", "grid_density")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    LATENCY_TEST_MODE_FIELD_NUMBER: _ClassVar[int]
    GRID_DENSITY_FIELD_NUMBER: _ClassVar[int]
    action: MessageAction.Enum
    request_id: int
    latency_test_mode: int
    grid_density: int
    def __init__(self, action: _Optional[_Union[MessageAction.Enum, str]] = ..., request_id: _Optional[int] = ..., latency_test_mode: _Optional[int] = ..., grid_density: _Optional[int] = ...) -> None: ...
