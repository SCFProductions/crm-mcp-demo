"""Tests the server the way an AI app uses it: through an MCP client."""

import asyncio
import shutil

import pytest
from mcp import Client

import server
from contacts import ContactBook


@pytest.fixture(autouse=True)
def temporary_data(tmp_path, monkeypatch):
    """Use a copy, so tests never change the demo contacts."""
    copy = tmp_path / "contacts.csv"
    shutil.copy(server.HERE / "data" / "contacts.csv", copy)
    monkeypatch.setattr(server, "book", ContactBook(copy))


def call(tool, **arguments):
    async def run():
        async with Client(server.mcp) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(run())


def test_only_two_tools_exist():
    async def run():
        async with Client(server.mcp) as client:
            return {t.name for t in (await client.list_tools()).tools}

    assert asyncio.run(run()) == {"search_contacts", "add_contact"}


def test_search_through_mcp():
    result = call("search_contacts", query="Bakker Logistics")
    assert not result.is_error
    assert "Jan Bakker" in result.content[0].text


def test_ai_gets_a_useful_error():
    result = call(
        "add_contact", name="Jan", email="jan@bakker-logistiek.example"
    )
    assert result.is_error
    assert "already belongs to Jan Bakker" in result.content[0].text
