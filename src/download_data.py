"""Download and unpack the Open University dataset (CC BY 4.0) from UCI.

Usage: python src/download_data.py
Skips the download when the zip is already there, and always checks its hash.
"""
import hashlib
import zipfile
from pathlib import Path

import requests

URL = "https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip"
SHA256 = "f2ed1902616c1fe8d2824d872c0b7d2d72be435bf0124d077044fe4be2c6d3e4"
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    target = RAW / "oulad.zip"
    if not target.exists():
        print("Downloading about 47 MB ...")
        with requests.get(URL, stream=True, timeout=120) as response:
            response.raise_for_status()
            with target.open("wb") as out:
                for chunk in response.iter_content(1 << 20):
                    out.write(chunk)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    if digest != SHA256:
        raise SystemExit(f"Hash mismatch: {digest}. Delete {target} and try again.")
    with zipfile.ZipFile(target) as archive:
        archive.extractall(RAW / "oulad")
    print("Ready:", RAW / "oulad")


if __name__ == "__main__":
    main()
