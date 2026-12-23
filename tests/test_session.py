import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import engine


class SessionTests(unittest.TestCase):
    def test_public_mode_has_no_authentication_arguments(self):
        with engine.session_options(None) as options:
            self.assertEqual(options, [])
        with engine.session_options(engine.YouTubeSession()) as options:
            self.assertEqual(options, [])

    def test_browser_choice_is_explicit(self):
        session = engine.YouTubeSession(browser="firefox")
        with engine.session_options(session) as options:
            self.assertEqual(options, ["--cookies-from-browser", "firefox"])
        with self.assertRaises(ValueError):
            engine.YouTubeSession(browser="unknown")
        with self.assertRaises(ValueError):
            engine.YouTubeSession(browser="firefox", cookie_file=Path("cookies.txt"))

    def test_cookie_file_uses_a_temporary_copy(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "cookies.txt"
            source.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")
            with engine.session_options(engine.YouTubeSession(cookie_file=source)) as options:
                self.assertEqual(options[0], "--cookies")
                copy = options[1]
                self.assertNotEqual(source, copy)
                self.assertEqual(copy.read_bytes(), source.read_bytes())
                copy.write_text("updated", encoding="utf-8")
            self.assertFalse(copy.exists())
            self.assertEqual(source.read_text(encoding="utf-8"), "# Netscape HTTP Cookie File\n")

    def test_authentication_errors_are_recognized(self):
        self.assertEqual(engine.authentication_error("Sign in to confirm you’re not a bot."),
                         "YouTube requires sign-in")
        self.assertEqual(engine.authentication_error("ERROR: Could not copy Chrome cookie database."),
                         "Session unavailable")
        self.assertEqual(engine.authentication_error("ERROR: Failed to decrypt with DPAPI"),
                         "Session unavailable")
        self.assertIsNone(engine.authentication_error("Video unavailable"))

    def test_analysis_uses_selected_session(self):
        class Operation:
            def run(self, arguments):
                self.arguments = arguments
                return [json.dumps({"id": "example", "duration": 60})]

        operation = Operation()
        engine.inspect(operation, "https://www.youtube.com/watch?v=abcdefghijk",
                       engine.YouTubeSession(browser="edge"))
        self.assertEqual(operation.arguments[operation.arguments.index("--cookies-from-browser") + 1], "edge")


if __name__ == "__main__":
    unittest.main()
