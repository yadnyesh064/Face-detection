"""Download the MediaPipe Face Landmarker model next to this script.

    python download_model.py
"""

import os
import sys
import urllib.request

URL = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/face_landmarker.task"
)
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "face_landmarker.task")


def main() -> int:
    if os.path.exists(DEST):
        print(f"Model already present: {DEST}")
        return 0
    print(f"Downloading model to {DEST} ...")
    try:
        urllib.request.urlretrieve(URL, DEST + ".part")
        os.replace(DEST + ".part", DEST)
    except Exception as e:  # network, proxy, disk...
        print(f"Download failed: {e}", file=sys.stderr)
        print(f"Download it manually from:\n  {URL}\nand save it as:\n  {DEST}", file=sys.stderr)
        return 1
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
