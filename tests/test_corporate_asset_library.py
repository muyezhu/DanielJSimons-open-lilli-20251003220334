"""Tests for the corporate asset library connector (T-53)."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from open_lilli.corporate_asset_library import CorporateAssetLibrary
from open_lilli.models import AssetLibraryConfig


def test_search_assets_without_configuration_returns_empty() -> None:
    """When no DAM endpoint is configured, searches should return an empty list."""
    library = CorporateAssetLibrary()
    assert library.search_assets("query") == []


def test_get_brand_approved_image_strict_mode_uses_placeholder(tmp_path: Path) -> None:
    """Strict brand compliance should skip external fallbacks."""
    config = AssetLibraryConfig(brand_guidelines_strict=True)
    library = CorporateAssetLibrary(config)
    library.cache_dir = tmp_path

    placeholder_path = tmp_path / "placeholder.png"
    placeholder_path.touch()

    with patch.object(library, "search_assets", return_value=[]), \
         patch.object(library, "_create_brand_placeholder", return_value=placeholder_path) as mock_placeholder, \
         patch.object(library, "_get_external_fallback_image") as mock_external:
        result = library.get_brand_approved_image("finance", slide_index=1)

    assert result == placeholder_path
    mock_placeholder.assert_called_once()
    mock_external.assert_not_called()


def test_get_brand_approved_image_allows_fallback_when_enabled(tmp_path: Path) -> None:
    """When fallback is allowed, external sources should be used."""
    config = AssetLibraryConfig(brand_guidelines_strict=False, fallback_to_external=True)
    library = CorporateAssetLibrary(config)
    library.cache_dir = tmp_path

    fallback_path = tmp_path / "external.png"
    fallback_path.touch()

    with patch.object(library, "search_assets", return_value=[]), \
         patch.object(library, "_get_external_fallback_image", return_value=fallback_path) as mock_external:
        result = library.get_brand_approved_image("insights", slide_index=2)

    assert result == fallback_path
    mock_external.assert_called_once()


def test_download_asset_uses_cache(tmp_path: Path) -> None:
    """Assets should be cached locally after the first download."""
    config = AssetLibraryConfig(dam_api_url="https://assets.example.com", max_asset_size_mb=5)
    library = CorporateAssetLibrary(config)
    library.cache_dir = tmp_path

    asset_metadata = {
        "id": "123",
        "name": "Hero Image",
        "format": "png",
        "download_url": "https://assets.example.com/hero.png",
        "size_mb": 2,
    }

    response = MagicMock()
    response.content = b"binarydata"
    response.raise_for_status = MagicMock()
    library.session.get = MagicMock(return_value=response)

    first_path = library.download_asset(asset_metadata)
    assert first_path is not None
    library.session.get.assert_called_once()

    # Second call should hit the cache
    library.session.get.reset_mock()
    second_path = library.download_asset(asset_metadata)
    library.session.get.assert_not_called()
    assert second_path == first_path


def test_validate_asset_compliance_detects_large_file(tmp_path: Path) -> None:
    """Files exceeding the configured size should fail compliance."""
    config = AssetLibraryConfig(max_asset_size_mb=0)
    library = CorporateAssetLibrary(config)
    library.cache_dir = tmp_path

    large_file = tmp_path / "large.png"
    large_file.write_bytes(b"x" * 1024 * 1024)

    result = library.validate_asset_compliance(large_file)
    assert result["compliant"] is False
    assert any("File too large" in issue for issue in result["issues"])


def test_get_library_status_reports_cache(tmp_path: Path) -> None:
    """Library status should report cache usage even when API checks fail."""
    config = AssetLibraryConfig(dam_api_url="https://assets.example.com", api_key="secret")
    library = CorporateAssetLibrary(config)
    library.cache_dir = tmp_path

    cached = tmp_path / "cached.png"
    cached.touch()

    library.session.get = MagicMock(side_effect=Exception("network error"))

    status = library.get_library_status()
    assert status["cache_size"] == 1
    assert status["connected"] is False
    assert status["api_url"] == config.dam_api_url
    assert status["last_error"] is not None
