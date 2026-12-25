import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import slop_audit as sa

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.join(HERE, "..", "examples")


class TextAudit(unittest.TestCase):
    def test_slop_script_scores_high(self):
        with open(os.path.join(EX, "script-slop.txt"), encoding="utf-8") as f:
            r = sa.audit_text(f.read())
        self.assertGreaterEqual(r.score, 60)
        self.assertEqual(r.verdict, "JANGAN UPLOAD")
        codes = {x["code"] for x in r.findings}
        self.assertIn("generic_phrase", codes)
        self.assertIn("unsourced_claim", codes)
        self.assertIn("clickbait", codes)

    def test_clean_script_scores_low(self):
        with open(os.path.join(EX, "script-clean.txt"), encoding="utf-8") as f:
            r = sa.audit_text(f.read())
        self.assertLess(r.score, 30)
        self.assertEqual(r.verdict, "AMAN")

    def test_sourced_number_not_flagged(self):
        text = ("Menurut BPS, pengeluaran rata-rata Rp1,5 juta per bulan "
                "(sumber: BPS, Susenas 2024). " * 3)
        r = sa.audit_text(text)
        self.assertNotIn("number_no_ref", {x["code"] for x in r.findings})

    def test_short_text_no_crash(self):
        r = sa.audit_text("halo dunia")
        self.assertEqual(r.score, 0)

    def test_json_shape(self):
        d = sa.audit_text("x " * 50).to_dict("en")
        for key in ("score", "verdict", "findings", "metrics"):
            self.assertIn(key, d)


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required")
class MediaAudit(unittest.TestCase):
    def test_slop_design_scores_high(self):
        r = sa.audit_image(os.path.join(EX, "design-slop.png"))
        self.assertGreaterEqual(r.score, 50)
        codes = {x["code"] for x in r.findings}
        self.assertIn("neon_palette", codes)
        self.assertIn("arrow_suspect", codes)

    def test_clean_design_scores_low(self):
        r = sa.audit_image(os.path.join(EX, "design-clean.png"))
        self.assertLess(r.score, 30)

    def test_static_silent_video_flagged(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "static.mp4")
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                 "-i", "color=c=0x202020:s=720x1280:d=6:r=30",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", path],
                check=True)
            r = sa.audit_video(path)
        codes = {x["code"] for x in r.findings}
        self.assertIn("static_video", codes)
        self.assertIn("no_audio", codes)
        self.assertIn("no_subtitle", codes)


if __name__ == "__main__":
    unittest.main()
