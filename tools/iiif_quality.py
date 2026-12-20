"""Verify delivered JPEG dimensions, not institutional master metadata.
No network or dependencies. Pass bytes downloaded from the actual print URL.
"""
import struct

def jpeg_dimensions(data):
    if data[:2] != b'\xff\xd8':
        raise ValueError("Not a JPEG")
    i = 2
    while i < len(data):
        if data[i] != 255:
            raise ValueError("Invalid JPEG marker")
        while i < len(data) and data[i] == 255:
            i += 1
        if i >= len(data):
            break
        marker = data[i]
        i += 1
        if marker in (0xDA, 0xD9):
            break
        if marker == 1 or 0xD0 <= marker <= 0xD7:
            continue
        if i + 2 > len(data):
            break
        length = int.from_bytes(data[i:i+2], "big")
        if length < 2 or i + length > len(data):
            raise ValueError("Truncated JPEG segment")
        if marker in (0xC0,0xC1,0xC2,0xC3,0xC5,0xC6,0xC7,0xC9,0xCA,0xCB,0xCD,0xCE,0xCF):
            if length < 8:
                raise ValueError("Invalid frame")
            h,w = struct.unpack(">HH", data[i+3:i+7])
            if not w or not h:
                raise ValueError("Invalid dimensions")
            return w,h
        i += length
    raise ValueError("JPEG frame missing")

# Header inspection is not full image decoding. A successful decode must
# also be required before publication. AIC recommends 843px for browsing:
# https://api.artic.edu/docs/
# Never infer print dimensions from the museum's master thumbnail metadata.
