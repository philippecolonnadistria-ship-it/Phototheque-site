"""Local verification of actual downloaded JPEGs; requires Pillow.
No downloads, no publication. Run: python tools/verify_image_decode.py image.jpg
"""
import sys
import json
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageFile
from iiif_quality import jpeg_dimensions

def verify(data):
    ImageFile.LOAD_TRUNCATED_IMAGES = False
    expected = jpeg_dimensions(data)
    with Image.open(BytesIO(data)) as im:
        if im.format != "JPEG" or im.size != expected:
            raise ValueError("Unexpected image format or dimensions")
        im.verify()
    with Image.open(BytesIO(data)) as im:
        im.load()
        return {"width": im.width, "height": im.height, "decoded": True}

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: verify_image_decode.py image.jpg")
    print(json.dumps(verify(Path(sys.argv[1]).read_bytes())))
