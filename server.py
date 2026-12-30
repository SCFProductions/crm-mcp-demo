"""The MCP server: offers two tools to an AI such as Claude.

This file is thin on purpose. It describes the tools and passes requests on
to contacts.py, where the real rules live.

There is no tool to edit or delete contacts, so the AI can't do either
through this server.
"""

import logging
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from contacts import ContactBook, ContactError

HERE = Path(__file__).parent

# The AI app and this server talk through standard output. A stray print()
# would corrupt that conversation, so we write our log to a file instead.
# The log holds what happened, not names or emails, to protect privacy.
log = logging.getLogger("crm")
log.setLevel(logging.INFO)
log.propagate = False
_handler = logging.FileHandler(HERE / "activity.log", encoding="utf-8")
_handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
log.addHandler(_handler)

book = ContactBook(HERE / "data" / "contacts.csv")
mcp = MCPServer("crm-demo")


# Claude reads the text in triple quotes to decide when and how to use a tool.
@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
def search_contacts(query: str) -> dict:
    """Find contacts by name, company or email address.

    Ignores capitals, accents and legal forms such as B.V., and allows small
    spelling differences. If nothing is found, try once more with a shorter
    or translated term, for example 'Bakker' instead of 'Bakker Transport'.
    If the match is not exact, ask the user whether it is the right one.
    """
    try:
        result = book.search(query)
    except ContactError as error:
        log.info("search refused: %s", error)
        raise ToolError(str(error)) from error
    log.info("search ok: %d matches", result["total_matches"])
    return result


@mcp.tool(
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False)
)
def add_contact(name: str, email: str, company: str = "") -> dict:
    """Add one new contact. Search first to see if the person already exists.

    Each email address can only be added once; duplicates are refused.
    Existing contacts can't be changed or deleted with these tools.
    Only use details the user gave you. Never guess an email address.
    """
    try:
        contact = book.add(name, email, company)
    except ContactError as error:
        log.info("add refused")
        raise ToolError(str(error)) from error
    log.info("add ok")
    return {"status": "added", "contact": contact}


if __name__ == "__main__":
    mcp.run()
