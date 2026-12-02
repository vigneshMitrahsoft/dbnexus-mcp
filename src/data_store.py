
import json
from pathlib import Path
from typing import Optional

DATA_FILE = (
    Path(__file__).resolve().parent
    / "data"
    / "sample_data.json"
)


def load_diagrams() -> list[dict]:
    """Load diagrams from the JSON data file."""

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Sample data file not found: {DATA_FILE}"
        )

    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("diagrams", [])


def fetch_diagrams(
    search: str = "",
    page: int = 1,
    limit: int = 20
) -> dict:
    diagrams = load_diagrams()

    if search:
        search_term = search.lower()

        diagrams = [
            d for d in diagrams
            if search_term in d["name"].lower()
        ]

    total = len(diagrams)

    start = (page - 1) * limit
    end = start + limit

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "diagrams": diagrams[start:end]
    }


def fetch_diagram(diagram_id: str) -> Optional[dict]:
    """Retrieve a diagram using its ID."""

    diagrams = load_diagrams()

    return next(
        (
            diagram for diagram in diagrams
            if diagram["id"] == diagram_id
        ),
        None
    )
