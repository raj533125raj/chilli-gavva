"""What the printable packs share when they draw their pictures."""


def _font(size: int, bold: bool = False):
    from PIL import ImageFont      # here, not above: the website is built on a machine without the picture tool
    try:
        import mockups
        face = mockups.font("bold" if bold else "regular", size)
        if face is not None:
            return face
    except Exception:
        pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()
