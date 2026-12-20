from typing import Annotated
from pydantic import BaseModel, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _split_csv(v):
    return [t.strip() for t in v.split(",") if t.strip()] if isinstance(v, str) else v


class CalendarServerConfig(BaseModel):
    """apple-calendar-server on Malcolm — real Apple Calendar via EventKit,
    replacing Google Calendar as gateway's calendar backend."""
    base_url: str = ""
    bearer_token: str = ""


class RemindersServerConfig(BaseModel):
    """apple-reminders-server on Malcolm — real Apple Reminders via EventKit,
    replacing Radicale as the reminders backend."""
    base_url: str = ""
    bearer_token: str = ""


class ContactsServerConfig(BaseModel):
    """apple-contacts-server on Malcolm — real macOS Contacts via the Contacts
    framework, replacing Radicale as the contacts backend."""
    base_url: str = ""
    bearer_token: str = ""


class RemindersConfig(BaseModel):
    """Geocoding for the Reminders tools' location_name. The /v1 sync API and
    its api_tokens were removed (gateway#1); the iOS client never shipped."""
    nominatim_url: str = ""


class ServerConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 4203
    # Each entry is `label:secret` or a bare secret (see mcp_pim.auth.parse_clients).
    auth_tokens: Annotated[list[str], NoDecode] = []

    @field_validator("auth_tokens", mode="before")
    @classmethod
    def _split_tokens(cls, v):
        return _split_csv(v)


class UsageLogConfig(BaseModel):
    """Per-request `/mcp` usage logging. Always writes to stdout (lines prefixed
    `usage `); also appends pure JSONL to `path` when set, rotating it. The
    deployment sets the path in the container env; locally, unset means
    stdout-only (gateway's own default, and it keeps a bare local run from
    trying to write /var/log)."""
    enabled: bool = True
    path: str = ""
    max_bytes: int = 10_485_760
    backups: int = 5


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MCP_PIM_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    calendar_server: CalendarServerConfig = CalendarServerConfig()
    reminders_server: RemindersServerConfig = RemindersServerConfig()
    contacts_server: ContactsServerConfig = ContactsServerConfig()
    reminders: RemindersConfig = RemindersConfig()
    server: ServerConfig = ServerConfig()
    usage_log: UsageLogConfig = UsageLogConfig()
