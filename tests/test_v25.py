import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.orchestrator import companion_reply
from core.feature_registry import all_features
from core.self_awareness import VERSION

def test_version_matches_release_file():
    version_file = Path(__file__).resolve().parents[1] / "VERSION"
    assert VERSION == version_file.read_text().strip()

def test_laksheetha_reply_does_not_inject_creator_identity():
    reply = companion_reply("no i am confused about my life ... Laksheetha")
    assert "Laksheetha" in reply
    assert "creator" not in reply.lower()
    assert "Ezhil Nilavan" not in reply

def test_expansion_is_grounded():
    reply = companion_reply("do you know the expansion of your name EZLA")
    assert "Ezhil AI" in reply
    assert "Laksheetha" not in reply

def test_feature_registry_has_12_core_pillars_plus_v25_extras():
    features = all_features()
    assert len(features) >= 14
    assert features["always_there"]["status"] == "available"
    assert features["connect"]["status"] == "setup_required"

def test_greeting_is_short_and_natural():
    reply = companion_reply("hey ezla")
    assert reply.startswith("Heeeyyy")
    assert "creator" not in reply.lower()

def test_affection_reply_is_direct():
    reply = companion_reply("do you love me")
    assert "Love you toooo" in reply
    assert "I am an AI" not in reply


def test_exaggerated_greeting_variants_are_handled_without_llm():
    assert companion_reply("heyy ezlaaaa").startswith("Heeeyyy!")
    assert companion_reply("aII ezla").startswith("Heeeyyy!")

def test_read_screen_routes_to_screen_tool():
    from core.orchestrator import _nl
    assert _nl("read screen") == "/screen"
    assert _nl("please read my screen") == "/screen"
    assert _nl("what do you see on my screen?") == "/screen"
