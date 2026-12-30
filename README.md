# CRM demo: a small, safe MCP server for Claude

**[Watch the video demo](https://youtu.be/nnQas65JrlM)**

Lets Claude search a contact list and add new contacts, and nothing else.
Built with Python and the official MCP SDK. All contacts are invented.

> **You:** Do we have someone at Bakker Logistics?
>
> **Claude:** I found two people at Bakker Logistiek B.V.: Jan Bakker and
> Fatima El Amrani. Is that the company you mean?

## What it can do

| Tool | What it does |
|---|---|
| `search_contacts` | Finds contacts by name, company or email |
| `add_contact` | Adds one new contact |

## Safety rules

These are enforced in code, not by asking the AI to behave.

- **No editing or deleting.** Those tools don't exist.
- **No bulk changes.** At most 5 new contacts per minute.
- **No duplicates.** Each email address can only be added once.
- **Checked input.** Invalid emails and spreadsheet formulas are refused.
- **Limited results.** A search returns at most 20 contacts, and an empty
  search is refused.
- **Activity log.** `activity.log` records each search and addition, without
  names or email addresses.

## Setup on a Mac

You need [uv](https://docs.astral.sh/uv/), which also installs Python if
needed, and Claude Code or Claude Desktop.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # only if you don't have uv
cd path/to/crm-mcp-demo
uv sync
uv run pytest
```

### Claude Code

Run this inside the project folder:

```bash
claude mcp add crm-demo -- uv --directory "$PWD" run server.py
claude mcp list
```

Then start `claude` in the same folder and ask a question.

### Claude Desktop

Add this to `claude_desktop_config.json`. Replace both paths: `which uv` shows
the first one and `pwd`, run inside the project folder, shows the second.

```json
{
  "mcpServers": {
    "crm-demo": {
      "command": "/full/path/to/uv",
      "args": ["--directory", "/full/path/to/crm-mcp-demo", "run", "server.py"]
    }
  }
}
```

Quit Claude Desktop completely and open it again.

## How it is organized

| File | Purpose |
|---|---|
| `server.py` | Describes the two tools to the AI |
| `contacts.py` | The rules: searching, checking and saving |
| `data/contacts.csv` | Invented contacts |
| `tests/` | Automated tests |

## Current limits

This version runs on one computer and stores contacts in a CSV file. Google
Sheets, online hosting and login are the next steps.
