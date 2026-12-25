"""V1-N-4: the fonts inside a PDF hold only letters that can be printed, and these look exactly as before."""
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw, ImageFont

import pdf_fonts

CHARS = "".join(bytes([c]).decode("cp1252", "ignore") for c in range(33, 256))


class SmallFonts(unittest.TestCase):
    def draw(self, path):
        font = ImageFont.truetype(str(path), 30, layout_engine=ImageFont.Layout.BASIC)
        image = Image.new("L", (1500, 340), 255)
        for n in range(0, len(CHARS), 40):
            ImageDraw.Draw(image).text((8, 6 + n // 40 * 54), " ".join(CHARS[n:n + 40]), font=font, fill=0)
        return image.tobytes()

    def test_every_letter_looks_the_same_and_the_font_is_small(self):
        for bold in (False, True):
            face = pdf_fonts.face(bold)
            with self.subTest(face["name"]), tempfile.TemporaryDirectory() as temp:
                small = Path(temp) / "small.ttf"
                small.write_bytes(face["data"])
                self.assertEqual(self.draw(small), self.draw(pdf_fonts.ROOT / (face["name"] + ".ttf")))
                self.assertLess(len(face["compressed"]), 25_000)                       # 194 KB with all letters of the world
                self.assertEqual(len(face["widths"]), 224)

    def test_the_checksum_of_the_file_is_right(self):
        import struct
        data = pdf_fonts.face(False)["data"]
        data += b"\0" * (-len(data) % 4)
        self.assertEqual(sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF, 0xB1B0AFBA)


if __name__ == "__main__":
    unittest.main()
