"""Download the PII model into app/models/, pinned to one revision and checked by SHA-256.

    python packaging/fetch_models.py

Run once before running Veil from source or building it. The app never downloads anything itself:
the model is bundled, and screenshots stay on the device.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

REPO = "Wismut/nym-pii-multilingual-small"  # MIT license
REVISION = "4348999cd3c2e20c49615e9af7c6bbb45b64cd85"
FILES = {  # file in the repo -> (saved as, sha256)
    "edge-int8/model_int8.onnx": ("model_int8.onnx", "e9a3a8c8cd55b3bcf329de5a9307cfae5053ce93c00330c33facd022e60daa17"),
    "edge-int8/tokenizer.json": ("tokenizer.json", "c299144e68dfec1dc536204a7ae3712710c5c6cade9269a83f5042250d47d8de"),
    "edge-int8/config.json": ("config.json", "3f07065571e22bb73eba28ddb1fae4509c0cf703762e3bfa7a6ab2111cf7cb88"),
}
DEST = Path(__file__).resolve().parent.parent / "app" / "models" / "nym"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    for src, (name, want) in FILES.items():
        path = DEST / name
        if path.exists() and sha256(path) == want:
            continue
        url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{src}"
        print(f"downloading {url}")
        urllib.request.urlretrieve(url, path)
        if sha256(path) != want:
            path.unlink()
            sys.exit(f"{name}: checksum mismatch, download removed")
    print(f"model ready in {DEST}")


if __name__ == "__main__":
    main()
