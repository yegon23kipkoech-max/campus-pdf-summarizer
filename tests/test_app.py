import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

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


class GenerateNotesTests(unittest.TestCase):
    def make_client(self, output_text):
        client = Mock()
        client.files.upload.return_value = SimpleNamespace(
            name="files/test-pdf",
            uri="https://example.test/files/test-pdf",
            mime_type="application/pdf",
        )
        client.interactions.create.return_value = SimpleNamespace(
            output_text=output_text
        )
        return client

    def test_uses_interactions_api_and_cleans_up_uploaded_pdf(self) -> None:
        client = self.make_client("# Study guide")
        pdf_file = SimpleNamespace(name="course.pdf")

        with patch.object(app.genai, "Client", return_value=client):
            notes = app.generate_notes(pdf_file, app.STUDY_GUIDE, "test-key")

        request = client.interactions.create.call_args.kwargs
        self.assertEqual(notes, "# Study guide")
        self.assertEqual(request["model"], "gemini-3.5-flash-lite")
        self.assertEqual(
            request["input"],
            [
                {
                    "type": "document",
                    "uri": "https://example.test/files/test-pdf",
                    "mime_type": "application/pdf",
                },
                {"type": "text", "text": app.PROMPTS[app.STUDY_GUIDE]},
            ],
        )
        self.assertFalse(request["store"])
        self.assertFalse(request["stream"])
        client.files.delete.assert_called_once_with(name="files/test-pdf")
        client.close.assert_called_once()

    def test_rejects_uploaded_file_without_required_metadata(self) -> None:
        client = self.make_client("# Study guide")
        client.files.upload.return_value.uri = None

        with (
            patch.object(app.genai, "Client", return_value=client),
            self.assertRaisesRegex(RuntimeError, "incomplete metadata"),
        ):
            app.generate_notes(
                SimpleNamespace(name="course.pdf"),
                app.STUDY_GUIDE,
                "test-key",
            )

        client.interactions.create.assert_not_called()
        client.files.delete.assert_called_once_with(name="files/test-pdf")
        client.close.assert_called_once()

    def test_rejects_empty_interaction_output_and_cleans_up(self) -> None:
        client = self.make_client(None)

        with (
            patch.object(app.genai, "Client", return_value=client),
            self.assertRaisesRegex(RuntimeError, "empty response"),
        ):
            app.generate_notes(
                SimpleNamespace(name="course.pdf"),
                app.STUDY_GUIDE,
                "test-key",
            )

        client.files.delete.assert_called_once_with(name="files/test-pdf")
        client.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
