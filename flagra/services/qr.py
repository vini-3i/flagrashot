import zxingcpp
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage


def read(picture):
    gray = picture.toImage().convertToFormat(QImage.Format_Grayscale8)
    for image in (gray, gray.scaled(gray.size() * 2, Qt.KeepAspectRatio)):
        data = bytes(image.constBits())
        pillow = Image.frombytes("L", (image.width(), image.height()), data, "raw", "L",
                                 image.bytesPerLine())
        found = list(dict.fromkeys(code.text for code in zxingcpp.read_barcodes(pillow) if code.text))
        if found:
            return found
    return []
