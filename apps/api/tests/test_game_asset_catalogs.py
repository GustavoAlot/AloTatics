import pytest
from scripts.build_game_asset_catalogs import (
    SourceCatalog,
    check_catalogs,
    normalize_catalog,
    safe_file,
)


def catalog(entries: dict[str, object]) -> SourceCatalog:
    return SourceCatalog.model_validate({"version": "19.1.0", "data": entries})


def entry(identifier: str, name: str = "Ahri", **images: str) -> dict[str, object]:
    return {"id": identifier, "name": name, "image": {"group": "tft-champion", **images}}


def test_new_icons_take_precedence_and_legacy_splash_remains_supported() -> None:
    modern = catalog({"DA_19_Ahri": entry("DA_19_Ahri", full="Splash.png", icon="Square.png")})
    assert normalize_catalog(modern, "champion", 19)["DA_19_Ahri"].file == "Square.png"
    variant = catalog({"DA_Seraphine19_Indie": entry("DA_Seraphine19_Indie", full="Seraphine.png")})
    assert (
        normalize_catalog(variant, "champion", 19)["DA_Seraphine19_Indie"].file == "Seraphine.png"
    )
    legacy = catalog(
        {
            "Maps/Shipping/Map22/Sets/TFTSet13/Shop/TFT13_Akali": entry(
                "TFT13_Akali", full="Akali.TFT_Set13.png"
            )
        }
    )
    assert normalize_catalog(legacy, "champion", 13)["TFT13_Akali"].file == "Akali.TFT_Set13.png"
    assert normalize_catalog(legacy, "champion", 19) == {}


def test_unavailable_images_and_nameless_placeholders_do_not_create_urls() -> None:
    source = catalog(
        {
            "DA_19_Ahri": entry("DA_19_Ahri", full=""),
            "DA_19_Dummy": entry("DA_19_Dummy", name="", full="dummy.png"),
        }
    )
    result = normalize_catalog(source, "champion", 19)
    assert result["DA_19_Ahri"].file is None
    assert "DA_19_Dummy" not in result


def test_ambiguous_ids_are_not_assigned_an_arbitrary_image() -> None:
    source = catalog(
        {"A": entry("DA_19_Ahri", full="first.png"), "B": entry("DA_19_Ahri", full="second.png")}
    )
    assert normalize_catalog(source, "champion", 19) == {}


@pytest.mark.parametrize(
    "filename", ["../secret.png", "//evil.test/a.png", "a.png?url=other", "a.svg"]
)
def test_image_paths_are_bounded_to_standalone_safe_files(filename: str) -> None:
    with pytest.raises(ValueError):
        safe_file(filename)


def test_recorded_official_catalogs_validate_offline() -> None:
    catalogs = check_catalogs()
    assert {item.set for item in catalogs} == {13, 15, 16, 18, 19}
    assert all(item.champion and item.trait and item.item for item in catalogs)
