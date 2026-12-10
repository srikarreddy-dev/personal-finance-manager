import pytest

from app.config import Settings


def test_deployed_database_target_must_match():
    settings = Settings(
        environment="production",
        database_url="postgresql://user:placeholder@stage.example.invalid/neondb",
        expected_database_host="stage.example.invalid",
        expected_database_name="neondb",
        jwt_secret_key="test-only-secret-value-with-at-least-32-characters",
        allowed_hosts="stage-api.example.invalid",
        cors_origins="https://stage-ui.example.invalid",
    )
    settings.validate_runtime()
    settings.expected_database_host = "other.example.invalid"
    with pytest.raises(RuntimeError, match="does not match"):
        settings.validate_runtime()
    settings.expected_database_host = ""
    with pytest.raises(RuntimeError, match="explicit expected database"):
        settings.validate_runtime()
