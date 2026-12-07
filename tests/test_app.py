import os
import unittest
from unittest.mock import patch

import app
from streamlit.errors import StreamlitSecretNotFoundError


class MissingSecrets:
    def __getitem__(self, key: str) -> str:
        raise StreamlitSecretNotFoundError("No secrets file configured")


class GetApiKeyTests(unittest.TestCase):
    def test_prefers_streamlit_secret(self) -> None:
        with (
            patch.object(app.st, "secrets", {"GEMINI_API_KEY": "streamlit-key"}),
            patch.dict(os.environ, {"GEMINI_API_KEY": "environment-key"}),
        ):
            self.assertEqual(app.get_api_key(), "streamlit-key")

    def test_falls_back_to_environment_when_secret_is_missing(self) -> None:
        with (
            patch.object(app.st, "secrets", {}),
            patch.dict(os.environ, {"GEMINI_API_KEY": "environment-key"}),
        ):
            self.assertEqual(app.get_api_key(), "environment-key")

    def test_falls_back_when_secrets_file_is_missing(self) -> None:
        with (
            patch.object(app.st, "secrets", MissingSecrets()),
            patch.dict(os.environ, {"GEMINI_API_KEY": "environment-key"}),
        ):
            self.assertEqual(app.get_api_key(), "environment-key")

    def test_returns_none_when_no_key_is_configured(self) -> None:
        with (
            patch.object(app.st, "secrets", {}),
            patch.dict(os.environ, {"GEMINI_API_KEY": ""}),
        ):
            self.assertIsNone(app.get_api_key())


if __name__ == "__main__":
    unittest.main()
