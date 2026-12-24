import os
import core.paths as paths
import config.settings as settings


def test_vosk_path_uses_user_cache():
    expected = os.path.join(
        os.path.expanduser("~"),
        ".cache",
        "vosk",
        "vosk-model-small-en-us-0.15"
    )
    assert settings.VOSK_MODEL_PATH == expected


def test_wake_path_under_resource_dir():
    assert str(paths.resource_dir()) in settings.WAKE_MODEL_PATH


def test_ollama_tags_url_value():
    assert settings.OLLAMA_TAGS_URL == "http://localhost:11434/api/tags"
