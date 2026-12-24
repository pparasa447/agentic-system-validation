import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from ai_validation import ollama
from history import recent
from semantic import semantic_retrieve

class AuditTests(unittest.TestCase):
    def test_empty_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"empty.db"
            sqlite3.connect(path).close()
            self.assertEqual(recent(path), [])

    def test_invalid_embeddings(self):
        with self.assertRaisesRegex(ValueError, "embedding count"):
            semantic_retrieve("USB", embedder=lambda texts: [])

    @patch("ai_validation.urlopen")
    def test_invalid_model_response(self, urlopen):
        response = MagicMock()
        response.read.return_value = json.dumps({"message":{"content":json.dumps({"hypotheses":{}})}}).encode()
        urlopen.return_value.__enter__.return_value = response
        with self.assertRaisesRegex(ValueError, "hypotheses"):
            ollama("USB error", {}, "mock")
