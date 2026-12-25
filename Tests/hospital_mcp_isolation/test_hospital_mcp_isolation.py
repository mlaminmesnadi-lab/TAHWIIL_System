"""Unit and end-to-end MCP stdio tests for the isolated hospital server."""

import asyncio
import importlib.util
import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.shared.exceptions import MCPError

ISOLATION_DIR = Path(__file__).resolve().parent
SERVER_PATH = ISOLATION_DIR / "server.py"
DATA_PATH = ISOLATION_DIR / "hospital_a_beds.json"


def _load_server_module():
    """Load the isolated MCP server module directly by path."""
    spec = importlib.util.spec_from_file_location("isolated_hospital_mcp_server", SERVER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _extract_int_result(call_result) -> int:
    """Extract the integer bed count from an MCP CallToolResult."""
    assert not call_result.is_error, f"Unexpected tool error: {call_result.content}"
    if isinstance(call_result.structured_content, dict) and "result" in call_result.structured_content:
        return int(call_result.structured_content["result"])
    if isinstance(call_result.structured_content, int):
        return call_result.structured_content
    assert call_result.content, "Expected non-empty content in tool response"
    return int(call_result.content[0].text)


# ---------------------------------------------------------------------------
# Direct function / unit tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "specialty, expected_beds",
    [
        ("ICU", 5),
        ("Emergency", 2),
        ("Cardiology", 0),
    ],
)
def test_get_available_beds_existing_and_zero_specialties(
    specialty: str, expected_beds: int
) -> None:
    """Verify exact lookup for positive and zero-bed specialties."""
    server = _load_server_module()
    assert server.get_available_beds(specialty) == expected_beds


@pytest.mark.parametrize(
    "specialty, expected_beds",
    [
        ("  icu  ", 5),
        ("iCu", 5),
        ("  eMeRgEnCy\t", 2),
        ("CARDIOLOGY", 0),
    ],
)
def test_get_available_beds_case_and_whitespace_normalization(
    specialty: str, expected_beds: int
) -> None:
    """Verify specialty names are trimmed and matched case-insensitively."""
    server = _load_server_module()
    assert server.get_available_beds(specialty) == expected_beds


@pytest.mark.parametrize("specialty", ["Neurology", "Pediatrics", "", "   "])
def test_get_available_beds_unknown_or_empty_specialty(specialty: str) -> None:
    """Verify unknown or blank specialties return 0 without raising."""
    server = _load_server_module()
    assert server.get_available_beds(specialty) == 0


def test_get_available_beds_missing_data_file_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify missing bed-data JSON raises FileNotFoundError."""
    server = _load_server_module()
    monkeypatch.setattr(server, "DATA_FILE", tmp_path / "does_not_exist.json")
    monkeypatch.delenv("TAHWIL_TEST_BEDS_FILE", raising=False)
    with pytest.raises(FileNotFoundError):
        server.get_available_beds("ICU")


# ---------------------------------------------------------------------------
# End-to-end MCP stdio client tests
# ---------------------------------------------------------------------------


def test_stdio_mcp_tool_discovery_and_bed_queries() -> None:
    """Launch isolated server over stdio and verify tool discovery and queries."""

    async def _run() -> None:
        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(SERVER_PATH)],
        )
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                tools_result = await session.list_tools()
                tool_names = [tool.name for tool in tools_result.tools]
                assert "get_available_beds" in tool_names

                cases = [
                    ("ICU", 5),
                    ("  emergency  ", 2),
                    ("Cardiology", 0),
                    ("Neurology", 0),
                ]
                for specialty, expected in cases:
                    result = await session.call_tool(
                        "get_available_beds",
                        arguments={"specialty": specialty},
                    )
                    assert _extract_int_result(result) == expected

    asyncio.run(_run())


def test_stdio_mcp_error_and_edge_handling() -> None:
    """Verify invalid arguments, unknown tools, and missing-data errors over stdio."""

    async def _run_invalid_calls() -> None:
        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(SERVER_PATH)],
        )
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                # Missing required 'specialty' argument should return tool/protocol error
                try:
                    missing_arg_result = await session.call_tool(
                        "get_available_beds",
                        arguments={},
                    )
                    assert missing_arg_result.is_error is True
                except MCPError:
                    pass

                # Unknown tool call should fail cleanly without breaking session
                try:
                    unknown_tool_result = await session.call_tool(
                        "unknown_tool",
                        arguments={},
                    )
                    assert unknown_tool_result.is_error is True
                except MCPError:
                    pass

                # Session remains healthy for subsequent valid queries
                valid_result = await session.call_tool(
                    "get_available_beds",
                    arguments={"specialty": "ICU"},
                )
                assert _extract_int_result(valid_result) == 5

    async def _run_missing_file_error() -> None:
        missing_path = DATA_PATH.parent / "nonexistent_beds.json"
        env = os.environ.copy()
        env["TAHWIL_TEST_BEDS_FILE"] = str(missing_path)
        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(SERVER_PATH)],
            env=env,
        )
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool(
                    "get_available_beds",
                    arguments={"specialty": "ICU"},
                )
                assert result.is_error is True

    asyncio.run(_run_invalid_calls())
    asyncio.run(_run_missing_file_error())
