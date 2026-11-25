"""The agent's only way to UnderCover's records: the backend's API."""

import httpx

BACKEND_URL = "http://localhost:8000"
REFUSALS = (404, 409, 422)


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=30)


def request(method: str, path: str, body: dict | None = None) -> httpx.Response:
    """Call the API and return its response."""
    with backend() as client:
        return client.request(method, f"/api/{path}", json=body)


def fetch(path: str) -> dict:
    """Get a record the agent cannot work without."""
    response = request("GET", path)
    response.raise_for_status()
    return response.json()
