"""Tests for mp4_diagnose. Run: python3 -m unittest -v test_mp4_diagnose.py"""
import os
import struct
import tempfile
import unittest

from mp4_diagnose import diagnose, read_top_level_boxes


def box(kind, payload=b""):
    return struct.pack(">I4s", 8 + len(payload), kind.encode()) + payload


class Mp4DiagnoseTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, data):
        path = os.path.join(self.tmp.name, "f.mp4")
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def test_healthy_file_has_no_findings(self):
        path = self.write(box("ftyp", b"isom0000") + box("moov", b"x" * 16) + box("mdat", b"y" * 32))
        findings, boxes = diagnose(path)
        self.assertEqual(findings, [])
        self.assertEqual([b[0] for b in boxes], ["ftyp", "moov", "mdat"])

    def test_missing_moov_is_reported(self):
        path = self.write(box("ftyp", b"isom0000") + box("mdat", b"y" * 32))
        findings, _ = diagnose(path)
        self.assertTrue(any("'moov'" in f for f in findings))
        self.assertTrue(any("index is missing" in f for f in findings))

    def test_truncated_box_is_reported_with_its_offset(self):
        good = box("ftyp", b"isom0000") + box("moov", b"x" * 16)
        cut = struct.pack(">I4s", 1000, b"mdat") + b"z" * 20  # declares 1000 bytes, has 28
        path = self.write(good + cut)
        findings, boxes = diagnose(path)
        mdat = [b for b in boxes if b[0] == "mdat"][0]
        self.assertTrue(mdat[3], "mdat should be marked truncated")
        self.assertTrue(any(f"byte {len(good)}" in f and "cut short" in f for f in findings))

    def test_partial_header_is_reported(self):
        path = self.write(box("ftyp", b"isom0000") + box("moov", b"x" * 16) + b"\x00\x00")
        _, boxes = diagnose(path)
        self.assertEqual(boxes[-1][0], "<partial header>")
        self.assertTrue(boxes[-1][3])

    def test_not_an_mp4_is_reported(self):
        path = self.write(box("abcd", b"1234") + box("moov", b"x" * 8))
        findings, _ = diagnose(path)
        self.assertTrue(any("may not be an MP4" in f for f in findings))

    def test_empty_file(self):
        path = self.write(b"")
        findings, boxes = diagnose(path)
        self.assertEqual(boxes, [])
        self.assertTrue(any("empty" in f for f in findings))

    def test_size_zero_means_to_end_of_file(self):
        path = self.write(box("ftyp", b"isom0000") + struct.pack(">I4s", 0, b"mdat") + b"q" * 40)
        _, boxes = diagnose(path)
        self.assertEqual(boxes[-1][0], "mdat")
        self.assertFalse(boxes[-1][3])

    def test_large_size_header(self):
        payload = b"w" * 24
        large = struct.pack(">I4sQ", 1, b"mdat", 16 + len(payload)) + payload
        path = self.write(box("ftyp", b"isom0000") + box("moov", b"x" * 8) + large)
        _, boxes = diagnose(path)
        self.assertEqual(boxes[-1][0], "mdat")
        self.assertFalse(boxes[-1][3])

    def test_tool_never_modifies_the_file(self):
        data = box("ftyp", b"isom0000") + box("mdat", b"y" * 32)
        path = self.write(data)
        diagnose(path)
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), data)


if __name__ == "__main__":
    unittest.main()
