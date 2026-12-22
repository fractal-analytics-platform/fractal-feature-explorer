import aiohttp
import streamlit as st
from yarl import URL

from fractal_feature_explorer.utils import ngio_io_caches


def test_get_http_store_handles_client_response_error(monkeypatch):
    """A ClientResponseError while probing an HTTP store gives None, not a crash."""
    url = URL("https://example.com/plates/plate.zarr/.zgroup")
    request_info = aiohttp.RequestInfo(url, "GET", {}, url)
    errors: list[str] = []

    def failing_store(*args, **kwargs):
        raise aiohttp.ClientResponseError(
            request_info, (), status=502, message="Proxy Error"
        )

    monkeypatch.setattr(ngio_io_caches, "fractal_fsspec_store", failing_store)
    monkeypatch.setattr(st, "error", lambda msg: errors.append(msg))

    store = ngio_io_caches._get_http_store.__wrapped__(
        "https://example.com/plates/plate.zarr", fractal_token=None
    )

    assert store is None
    assert len(errors) == 1
