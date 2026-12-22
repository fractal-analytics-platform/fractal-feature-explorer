from types import SimpleNamespace

import aiohttp
import streamlit as st
from yarl import URL

from fractal_feature_explorer.pages.setup_page import _plate_mode_setup


def _make_client_response_error(status: int = 502) -> aiohttp.ClientResponseError:
    url = URL("https://example.com/plates/plate.zarr/.zgroup")
    request_info = aiohttp.RequestInfo(url, "GET", {}, url)
    return aiohttp.ClientResponseError(
        request_info, (), status=status, message="Proxy Error"
    )


def _make_plate(image_paths: list[str]) -> SimpleNamespace:
    return SimpleNamespace(images_paths=lambda: image_paths)


def _patch_setup_page(monkeypatch, get_plate, errors: list[str]):
    monkeypatch.setattr(_plate_mode_setup, "sanify_and_validate_url", lambda url: url)
    monkeypatch.setattr(_plate_mode_setup, "get_ome_zarr_plate", get_plate)
    monkeypatch.setattr(st, "error", lambda msg: errors.append(msg))


def test_build_plate_setup_df_skips_plate_on_client_response_error(monkeypatch):
    """A plate that raises ClientResponseError is skipped, other plates still load."""
    errors: list[str] = []
    bad_url = "https://example.com/bad/plate.zarr"
    good_url = "https://example.com/good/plate.zarr"

    def get_plate(url: str):
        if url == bad_url:
            raise _make_client_response_error(status=502)
        return _make_plate(["B/01/0/0"])

    _patch_setup_page(monkeypatch, get_plate, errors)

    df = _plate_mode_setup.build_plate_setup_df([bad_url, good_url])

    assert df.height == 1
    assert df["plate_url"].to_list() == [good_url]
    assert df["image_url"].to_list() == [f"{good_url}/B/01/0/0"]
    assert len(errors) == 1
    assert bad_url in errors[0]


def test_build_plate_setup_df_skips_plate_on_images_paths_error(monkeypatch):
    """A ClientResponseError raised while listing wells skips only that plate."""
    errors: list[str] = []
    failing_url = "https://example.com/failing/plate.zarr"
    good_url = "https://example.com/good/plate.zarr"

    class FailingPlate:
        def images_paths(self):
            raise _make_client_response_error(status=403)

    def get_plate(url: str):
        if url == failing_url:
            return FailingPlate()
        return _make_plate(["A/02/1/0"])

    _patch_setup_page(monkeypatch, get_plate, errors)

    df = _plate_mode_setup.build_plate_setup_df([failing_url, good_url])

    assert df.height == 1
    assert df["plate_url"].to_list() == [good_url]
    assert len(errors) == 1
    assert failing_url in errors[0]
