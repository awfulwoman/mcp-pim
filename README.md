# mcp-pim

Standalone MCP server with the calendar, reminders and contacts tools that split out of [Gateway](https://github.com/awfulwoman/gateway) (the gateway MCP split, [meta#76](https://github.com/awfulwoman/meta/issues/76)): reading and writing Charlie's personal information management data. 18 tools, served as a stateless streamable-HTTP MCP at `/mcp`, gated by per-caller bearer tokens. The tools are thin HTTP clients over [apple-calendar-server](https://github.com/awfulwoman/apple-calendar-server), [apple-reminders-server](https://github.com/awfulwoman/apple-reminders-server) and [apple-contacts-server](https://github.com/awfulwoman/apple-contacts-server) on Malcolm, which talk to Charlie's real Apple Calendar, Reminders and Contacts on her Mac via EventKit and the Contacts framework.

## Tools (18 total)

### Calendar (6)

| Tool | Description |
|---|---|
| `list_calendars` | List all available calendars with their names. |
| `list_calendar_events` | List calendar events for a time period. `period` can be: `today`, `tomorrow`, `week` (next 7 days), `month` (next 30 days), or a custom range as `YYYY-MM-DD:YYYY-MM-DD`. |
| `search_calendar_events` | Search calendar events by title, location, or notes. Searches forward from today up to `days_ahead` days (default 90). |
| `create_calendar_event` | Create a calendar event. Dates in ISO 8601 format (e.g. `2026-04-10T14:00:00`). `calendar_name` is optional and defaults to the system default calendar. |
| `update_calendar_event` | Update fields on an existing calendar event by `event_id`. Only supplied (non-empty) fields are changed. |
| `delete_calendar_event` | Delete a calendar event by its `event_id` (obtained from `list_calendar_events` or `search_calendar_events`). |

### Reminders (6)

| Tool | Description |
|---|---|
| `list_reminder_lists` | List all reminder lists (distinct list names currently in use). |
| `list_reminders` | List reminders. Set `include_completed=true` to include completed reminders. Optionally filter by `list_name`. |
| `create_reminder` | Create a reminder. `due_iso` is an optional ISO 8601 date (`YYYY-MM-DD`) or timestamp (`YYYY-MM-DDTHH:MM:SSZ`). `priority`: 0=none, 1=high, 5=medium, 9=low. `location_name` is resolved to coordinates via the configured geocoder (fails if it can't be resolved); `arrive_or_leave` is `arrive` (default) or `leave`; `radius_m` is the geofence radius in metres (default 150). |
| `complete_reminder` | Mark a reminder as completed by title (case-insensitive substring match). |
| `delete_reminder` | Delete a reminder by title (case-insensitive substring match). Deletes the first match. |
| `search_reminders` | Search reminders by title or notes (case-insensitive). Includes both complete and incomplete. |

### Contacts (6)

| Tool | Description |
|---|---|
| `lookup_contact` | Look up contacts by name. Returns full details including email, phone, address, birthday, organisation, and notes. |
| `search_contacts` | Search contacts by name, email address, or phone number. Returns full contact details for matches. |
| `list_contacts` | List contacts alphabetically by name. `limit` controls max results (default 50). |
| `create_contact` | Create a contact. `emails`, `phones`, and `urls` are comma-separated lists. `birthday` is `YYYY-MM-DD`. Address fields describe a single postal address (all optional). |
| `update_contact` | Update a contact by `id` (see the `id` field returned by lookup/search/list). Any field left blank keeps its existing value; `emails`/`phones`/`urls` are comma-separated and, if provided, replace the existing list entirely. |
| `delete_contact` | Delete a contact by `id` (see the `id` field returned by lookup/search/list). |

## Running

```bash
# Install dependencies
uv sync

# HTTP mode (stateless MCP, default) — listens on the configured host/port
uv run mcp-pim

# stdio mode (spawned on demand)
uv run mcp-pim --transport stdio
```

### Docker

```bash
docker build -t mcp-pim .
docker run -d --name mcp-pim -p 4203:4203 --env-file .env \
  -e MCP_PIM_SERVER__HOST=0.0.0.0 mcp-pim
```

The image runs as a non-root `app` user (uid 1000) and owns
`/var/log/mcp-pim` for the usage log.

## Configuration

All config via environment variables (or `.env` file):

| Variable | Description |
|---|---|
| `MCP_PIM_CALENDAR_SERVER__BASE_URL` / `__BEARER_TOKEN` | apple-calendar-server's base URL and its API bearer token — the backend behind the calendar tools. |
| `MCP_PIM_REMINDERS_SERVER__BASE_URL` / `__BEARER_TOKEN` | apple-reminders-server's base URL and its API bearer token — the backend behind the reminders tools. |
| `MCP_PIM_CONTACTS_SERVER__BASE_URL` / `__BEARER_TOKEN` | apple-contacts-server's base URL and its API bearer token — the backend behind the contacts tools. |
| `MCP_PIM_REMINDERS__NOMINATIM_URL` | Nominatim (or compatible) geocoder base URL, used to resolve a reminder's `location_name` to coordinates. Unset = location reminders fail at creation time. |
| `MCP_PIM_SERVER__HOST` | HTTP server bind address (default 127.0.0.1). |
| `MCP_PIM_SERVER__PORT` | HTTP server port (default 4203). |
| `MCP_PIM_SERVER__AUTH_TOKENS` | Comma-separated bearer tokens required on `/mcp`. Each entry is `label:secret` (label names the caller in the usage log); a bare `secret` gets an auto label. Unset = auth disabled (startup warning). |
| `MCP_PIM_USAGE_LOG__ENABLED` | Log one JSON line per `/mcp` request (default `true`). |
| `MCP_PIM_USAGE_LOG__PATH` | Also append pure JSONL to this rotating file (default empty: stdout-only, like gateway; the deployment sets it to `/var/log/mcp-pim/usage.jsonl`). |
| `MCP_PIM_USAGE_LOG__MAX_BYTES` / `__BACKUPS` | Rotation size and kept-file count (defaults 10 MiB, 5). |

## Auth model

Every `/mcp` request must carry `Authorization: Bearer <token>`. Callers are
identified per purpose with `label:secret` entries in
`MCP_PIM_SERVER__AUTH_TOKENS` — one token per agent (`opencode`, `claude`,
`hermes`), each its own secret field on 1Password's **App - MCP Pim** item — and
the label, IP, tool and full arguments of every call are logged by the usage
middleware, so audit trails name the caller.

```json
{"ts":"2026-12-20T21:00:00.000000Z","caller":"opencode","ip":"172.17.0.1",
 "ua":"mcp/1.0","status":200,"duration_ms":9.3,
 "method":"tools/call","tool":"create_reminder","args":{"title":"Buy milk"},"rpc_id":3}
```

## Boundary

The backends are Charlie's real Apple systems — her Calendar, her Reminders,
her Contacts, all synced by Apple to her devices: this surface **writes real
data** on everything it names. The three `apple-*-server` backends hold their
own credentials; this server holds only their endpoints and tokens via
configuration, and adds per-caller bearer tokens on top. It exists to keep what
can write personal information management data small, named, and audited.
