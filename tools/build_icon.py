"""Rebuilds icon.ico from the drawing in iqamalock/ui/scene.py (needs Pillow)."""

import io
import sys
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QBuffer
from PySide6.QtGui import QGuiApplication

root = Path(__file__).parent.parent
sys.path.insert(0, str(root))
from iqamalock.ui.scene import icon_pixmap  # noqa: E402

app = QGuiApplication(["icon", "-platform", "offscreen"])
images = []
for size in (256, 128, 64, 48, 32, 24, 16):
    buffer = QBuffer()
    buffer.open(QBuffer.WriteOnly)
    icon_pixmap(size).save(buffer, "PNG")
    images.append(Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGBA"))
images[0].save(root / "icon.ico", append_images=images[1:], sizes=[i.size for i in images])
