import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import engine


class TimeRangeTests(unittest.TestCase):
    def test_timestamp_formats(self):
        for text, seconds in (("90", 90), ("1:30", 90), ("1:02:30", 3750), ("0:05.25", 5.25)):
            with self.subTest(text=text):
                self.assertEqual(engine.parse_timestamp(text), seconds)
                self.assertEqual(engine.parse_timestamp(engine.format_timestamp(seconds)), seconds)

    def test_invalid_timestamps(self):
        for text in ("", "-1", "1:60", "1:60:00", "1:2:3:4", "abc", "1e3", "0.1234"):
            with self.subTest(text=text), self.assertRaises(engine.DownloadError):
                engine.parse_timestamp(text)

    def test_range_validation(self):
        self.assertEqual(engine.validate_time_range((0, 60), 60), (0, 60))
        for selection, duration in (((10, 10), 60), ((30, 10), 60), ((-1, 10), 60),
                                    ((0, 61), 60), ((0, 10), None)):
            with self.subTest(selection=selection, duration=duration), self.assertRaises(engine.DownloadError):
                engine.validate_time_range(selection, duration)

    def test_full_and_clip_download_commands(self):
        info = {
            "id": "abcdefghijk", "title": "Sample", "duration": 60,
            "formats": [{"format_id": "18", "height": 720, "width": 1280,
                         "vcodec": "avc1", "acodec": "mp4a"}],
        }
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            full = RecordingOperation()
            full_file = engine.download(full, "https://example.com/video", info, folder,
                                        "mp4", 720, 192, lambda *_: None)
            self.assertNotIn("--download-sections", full.commands[0])
            self.assertNotIn("--cookies-from-browser", full.commands[0])
            self.assertEqual(full_file.name, "Sample [abcdefghijk].mp4")
            self.assertEqual(len(full.commands), 2)

            clip = RecordingOperation()
            updates = []
            clip_file = engine.download(clip, "https://example.com/video", info, folder,
                                        "mp4", 720, 192, lambda *update: updates.append(update),
                                        time_range=(10, 20), session=engine.YouTubeSession(browser="firefox"))
            self.assertIn("*10.000-20.000", clip.commands[0])
            self.assertIn("--force-keyframes-at-cuts", clip.commands[0])
            self.assertEqual(clip.commands[0][clip.commands[0].index("--cookies-from-browser") + 1], "firefox")
            self.assertEqual(Path(clip.commands[1][0]).name, "ffprobe.exe")
            # The clip contains VP9, so MP4 conversion must encode to H.264.
            self.assertIn("libx264", clip.commands[2])
            self.assertIn(("Preparing MP4", "50% converted", 50.0), updates)
            self.assertIn("[clip 0-10 to 0-20]", clip_file.name)


class RecordingOperation:
    def __init__(self):
        self.commands = []

    def check(self):
        pass

    def run(self, arguments, on_line):
        self.commands.append(arguments)
        name = Path(arguments[0]).name
        if name == "yt-dlp.exe":
            output = Path(str(arguments[arguments.index("--output") + 1]).replace("%(ext)s", "mkv"))
            output.write_bytes(b"source")
            on_line("TUBEDROP-FILE:" + json.dumps(str(output)))
        elif name == "ffprobe.exe":
            on_line(json.dumps({"streams": [{"codec_type": "video", "codec_name": "vp9"},
                                            {"codec_type": "audio", "codec_name": "opus"}]}))
        else:
            Path(arguments[-1]).write_bytes(b"converted")
            on_line("out_time_us=5000000")


if __name__ == "__main__":
    unittest.main()
