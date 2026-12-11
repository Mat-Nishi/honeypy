import logging
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from .enums import EventTypes, ErrorTypes, BaseFields, ExtraFields, StageTypes
import ipaddress
import uuid
from collections.abc import Callable
from typing import Any
from math import isfinite

class EventException(ValueError):
    pass

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "connection_id": getattr(record, "connection_id"),
            "created_at": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "src_ip": getattr(record, "src_ip"),
            "src_port": getattr(record, "src_port"),
            "event_type": getattr(record, "event_type"),
        }

        for field in (ExtraFields):
            if hasattr(record, field.value):
                log_entry[field.value] = getattr(record, field.value)

        return json.dumps(log_entry)

class SecureHandler(logging.FileHandler):
    def __init__(self, filename, mode="a", encoding="utf-8", delay=False, dir_mode=0o700, file_mode=0o600):
        self.file_mode = file_mode
        log_path = Path(filename)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(log_path.parent, dir_mode)
        
        super().__init__(filename, mode=mode, encoding=encoding, delay=delay)

    def _open(self):
        flags = os.O_CREAT | os.O_APPEND | os.O_WRONLY
        fd = os.open(self.baseFilename, flags, self.file_mode)
        os.fchmod(fd, self.file_mode)
        return os.fdopen(fd, self.mode, encoding=self.encoding)

def setup():
    events_logger = logging.getLogger("honeypy.events")
    events_logger.propagate = False
    diagnostics_logger = logging.getLogger("honeypy")
    events_logger.setLevel(logging.INFO)
    diagnostics_logger.setLevel(logging.DEBUG)
    json_handler = SecureHandler("logs/log.jsonl")
    json_handler.setFormatter(JsonFormatter())
    events_logger.addHandler(json_handler)

BASE_REQUIRED_FIELDS: set[str] = {f.value for f in BaseFields}
EVENT_SPECIFIC_FIELDS: dict[EventTypes, set[str]] = {
        EventTypes.CONNECTION_ERROR: {ExtraFields.ERROR_TYPE, ExtraFields.STAGE},
        EventTypes.VERSION_RECEIVED: {ExtraFields.VERSION},
        EventTypes.CONNECTION_END: {ExtraFields.DURATION, ExtraFields.STAGE},
 }
ERROR_SPECIFIC_FIELDS: dict[ErrorTypes, set[str]] = {
        ErrorTypes.INCOMPLETE_READ: {ExtraFields.PARTIAL}
}

def validate_event_log(payload):
    if BaseFields.EVENT_TYPE not in payload:
        raise EventException(f"Missing required field: {BaseFields.EVENT_TYPE}")

    _check_field(BaseFields.EVENT_TYPE, payload[BaseFields.EVENT_TYPE])
    event_type = EventTypes(payload[BaseFields.EVENT_TYPE])

    required = set(BASE_REQUIRED_FIELDS)
    required |= EVENT_SPECIFIC_FIELDS.get(event_type, set())
    
    error_type = payload.get(ExtraFields.ERROR_TYPE)

    if error_type is not None:
        _check_field(ExtraFields.ERROR_TYPE, error_type)
        required |= ERROR_SPECIFIC_FIELDS.get(error_type, set())

    missing = [field for field in required if payload.get(field) is None]
    if missing:
        raise EventException(f"Missing required fields for {event_type}: {', '.join(sorted(missing))}")

    unexpected = set(payload.keys() - required)
    if unexpected:
        raise EventException(f"Unexpected fields for {event_type}: {', '.join(sorted(unexpected))}")

    for field, value in payload.items():
        _check_field(field, value)

def log_event():
 pass

def _validate_uuid4(val):
    if not isinstance(val, str):
        raise TypeError("must be of type str")
    parsed = uuid.UUID(val)
    if str(parsed) != val.lower() or parsed.version != 4:
        raise EventException("must be a valid UUID4 string")

#def _validate_utc(val):
#    if not isinstance(val, str):
#        raise TypeError("must be of type str")
#    dt = datetime.fromisoformat(val)
#    if dt.tzinfo is None or dt.utcoffset().total_seconds() != 0: # type: ignore[union-attr]
#        raise EventException("must be ISO 8601 + UTC offset")

def _validate_ip(val):
    if not isinstance(val, str):
        raise TypeError("must be of type str")
    ipaddress.ip_address(val) #raises ValueError if failed

def _validate_port(val):
    if not isinstance(val, int) or isinstance(val, bool):
        raise TypeError("must be of type int")
    if val<0 or val>65535:
        raise EventException("is out of the accepted range")

# TODO: delete if not ever used
#def _validate_int(val):
#    if not isinstance(val, int) or isinstance(val, bool):
#        raise TypeError("must be of type int")

def _validate_float(val):
    if not isinstance(val, float):
        raise TypeError("must be of type float")

def _validate_str(val):
    if not isinstance(val, str):
        raise TypeError("must be of type str")

def _validate_hex(val):
    if isinstance(val, (bytes, bytearray, memoryview)):
        raise TypeError("contains un-encoded bytes; must be encoded to hex before logging")
    if not isinstance(val, str):
        raise TypeError("must be of type str")
    bytes.fromhex(val) #raises ValueError if failed

def _validate_enum(enum_cls):
    def _check(val):
        if not isinstance(val, str):
            raise TypeError("must be of type str")
        enum_cls(val)
    return _check

def _validate_duration(val):
    _validate_float(val)
    if not isfinite(val) or val < 0:
        raise EventException("must be finite and non-negative")

FIELD_VALIDATORS: dict[str, Callable[[Any], None]] = {
    BaseFields.CONNECTION_ID: _validate_uuid4,
    BaseFields.SOURCE_IP: _validate_ip,
    BaseFields.SOURCE_PORT: _validate_port,
    BaseFields.EVENT_TYPE: _validate_enum(EventTypes),
    ExtraFields.ERROR_TYPE: _validate_enum(ErrorTypes),
    ExtraFields.VERSION: _validate_str,
    ExtraFields.DURATION: _validate_duration,
    ExtraFields.STAGE: _validate_enum(StageTypes),
    ExtraFields.PARTIAL: _validate_hex,
}

def _check_field(field, val):
    validator = FIELD_VALIDATORS[field]
    try:
        validator(val)
    except (TypeError, ValueError) as e:
        raise EventException(f"{field} {e}") from e
