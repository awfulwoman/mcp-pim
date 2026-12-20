# mcp-pim

This surface serves **calendar, reminders and contacts**. Its per-caller tokens
(`opencode`, `claude`, `hermes`) are the access control; never widen a caller's
scope without Charlie.

- The tools write to Charlie's **live** Apple Calendar, Reminders and Contacts
  via the `apple-*-server` backends, and Apple syncs them to all her devices:
  every write is real and lands everywhere she reads them. There is no sandbox
  or dry-run mode.
- Calendar conventions (copied from Gateway):
  - "CO" = Charlie O'Hara
  - "AC" = Wifey (Charlie's wife)
- All configuration arrives via `MCP_PIM_*` environment variables (or `.env`).
  Never hard-code endpoints or tokens in code.
