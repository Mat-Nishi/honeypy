from enum import StrEnum

class EventTypes(StrEnum):
    CONNECTION_START = "connection_start"
    VERSION_RECEIVED = "version_received"
    CONNECTION_ERROR = "connection_error"
    CONNECTION_END   = "connection_end"

class ErrorTypes(StrEnum):
    TIMEOUT         = "timeout"
    INCOMPLETE_READ = "incomplete_read"
    OVERRUN         = "overrun"
    CONNECTION_LOST = "connection_lost"

class StageTypes(StrEnum):
    POST_VERSION_RECEIVED = "post_version_received"
    POST_BANNER_SENT      = "post_banner_sent"
    CONNECTED             = "connected"

class BaseFields(StrEnum):
    CONNECTION_ID = "connection_id"
    SOURCE_IP     = "src_ip"
    SOURCE_PORT   = "src_port"
    EVENT_TYPE    = "event_type"

class ExtraFields(StrEnum):
    ERROR_TYPE = "error_type"
    VERSION    = "version"
    DURATION   = "duration"
    STAGE      = "stage"
    PARTIAL    = "partial"
