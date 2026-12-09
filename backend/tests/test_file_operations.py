import asyncio
import tempfile
import unittest
from pathlib import Path

from app.tools.builtin.file_ops_tools import CreateFileTool


class FileOperationTests(unittest.TestCase):
    def test_create_file_writes_requested_content(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "notes" / "hello.txt"
            result = asyncio.run(CreateFileTool().execute(str(target), "hello JARVIS"))
            self.assertTrue(result.success)
            self.assertEqual(target.read_text(encoding="utf-8"), "hello JARVIS")

    def test_create_file_refuses_to_overwrite_existing_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "existing.txt"
            target.write_text("keep this", encoding="utf-8")
            result = asyncio.run(CreateFileTool().execute(str(target), "replace this"))
            self.assertFalse(result.success)
            self.assertEqual(target.read_text(encoding="utf-8"), "keep this")


if __name__ == "__main__":
    unittest.main()
