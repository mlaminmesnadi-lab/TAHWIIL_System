"""Isolated hospital MCP server for testing bed availability over stdio."""

import json
import os
from pathlib import Path
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("HospitalServer")

DATA_FILE = Path(__file__).resolve().parent / "hospital_a_beds.json"


def _resolve_data_file() -> Path:
    """Return the configured bed-data path, defaulting to the local test JSON."""
    override = os.environ.get("TAHWIL_TEST_BEDS_FILE")
    if override:
        return Path(override)
    return DATA_FILE


@mcp.tool()
def get_available_beds(specialty: str) -> int:
    """Return available bed count for a medical specialty (0 if unknown)."""
    data_path = _resolve_data_file()
    if not data_path.exists():
        raise FileNotFoundError(f"Missing data file: {data_path}")

    with data_path.open("r", encoding="utf-8") as file:
        beds_by_specialty: dict[str, int] = json.load(file)

    normalized = specialty.strip().lower()
    if not normalized:
        return 0

    for key, count in beds_by_specialty.items():
        if key.strip().lower() == normalized:
            return int(count)

    return 0


if __name__ == "__main__":
    mcp.run(transport="stdio")
