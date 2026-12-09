An SSH honeypot developed in python for learning purposes

## Event Data Schema (logs)
Each connection should have one connection_start and one connection_end, and may produce any number of error or message exchange events in between.

### Required fields for all events
| Field | Type | Rules |
|---|---|---|
| connection_id | string | UUID4, non-empty |
| created_at | string | ISO 8601 + UTC offset |
| src_ip | string | IPv4, IPv6 |
| src_port | number | Integer |
| event_type | string | Follow event types |

### Extra Fields (per event)
| Field | Type | Rules | Required at |
|---|---|---|---|
| error_type | string | Follow error types | connection_error |
| version | string | Escaped bytes (backslashreplace) | version_received |
| duration | number | Seconds, float | connection_end |
| stage | string | Follow stage types | connection_error, connection_end |
| partial | string | hex-encoded bytes | connection_error + incomplete_read |
> these fields are omitted for event types which do not require them

### Event Types
connection_start, version_received, connection_error, connection_end

### Connection Error Types
timeout, incomplete_read, overrun, connection_lost

### Stage Types
connected, post_banner_sent, post_version_received
> stage represents the step in which the connection was at when it ended (cleanly or due to errors)
