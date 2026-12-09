"""One scoped name contract for personal patterns and published reference queries."""

import pytest
from test_meta_reference import collect
from test_meta_reference import reference as reference
from test_observed_patterns import acquisition

from app.modules.analytics.patterns import patterns
from app.modules.meta.schemas import MetaQuery
from app.modules.players.identifiers import resolve_character
from app.modules.players.schemas import Unit


@pytest.mark.parametrize("name", ["Kai'Sa", "Kai’Sa", "kai sa", "KAISA", "kaisa"])
def test_punctuation_aliases_are_exact_normalized_names_not_fuzzy_guesses(name):
    result = resolve_character([("DA_Kaisa19", "Kaisa")], name)
    assert result.character_id == "DA_Kaisa19"
    assert resolve_character([("DA_Kaisa19", "Kaisa")], "kaisaa").status == "not_found"
    assert resolve_character([("DA_Kaisa19", "Kaisa")], "%Kaisa%").status == "not_found"


@pytest.mark.parametrize("name", ["K'Sante", "k’sante", "k sante", "ksante"])
def test_name_resolution_agrees_between_personal_patterns_and_meta(reference, name):
    _, service, provider = reference
    for lobby in provider.data.values():
        for board in lobby.boards:
            board.units[0].character_id = "TFT13_KSante"
    collect(service)
    meta = service.report(13, None, MetaQuery(view="builds", character_id=name))
    match = acquisition().match.model_copy(
        update={"units": [Unit(character_id="TFT13_KSante", tier=2)]}
    )
    personal = patterns([match], "profile", "riot", "unit_builds", character_id=name)
    assert (
        personal.character_resolution.character_id
        == meta.character_resolution.character_id
        == "TFT13_KSante"
    )
    assert personal.status == meta.status == "ok"
    missing = patterns([match], "profile", "riot", "unit_builds", character_id="not-a-champion")
    assert missing.status == "no_evidence" and missing.reason == "unknown_character"


def test_normalized_collision_is_ambiguous_and_canonical_identity_wins():
    catalog = [("TFT13_Kaisa", "Kaisa"), ("DA_Kaisa19", "Kai Sa")]
    assert resolve_character(catalog, "Kai'Sa").status == "ambiguous"
    assert resolve_character(catalog, "DA_Kaisa19").character_id == "DA_Kaisa19"
