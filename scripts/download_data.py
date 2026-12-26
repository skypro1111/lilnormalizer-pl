#!/usr/bin/env python3
"""Download skypro1111/lilnormalizer-pl-dataset into data/normalizer_pl/.

Usage:
    python3 scripts/download_data.py [--out data/normalizer_pl]
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from huggingface_hub import snapshot_download


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", default="skypro1111/lilnormalizer-pl-dataset")
    p.add_argument("--out", default="data/normalizer_pl")
    a = p.parse_args()

    snap = Path(snapshot_download(repo_id=a.repo, repo_type="dataset", allow_patterns=["splits/*", "aux_tables/*", "fixes/*"]))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    for sub in ("splits", "aux_tables", "fixes"):
        src_dir = snap / sub
        if not src_dir.exists():
            continue
        for f in sorted(src_dir.iterdir()):
            if f.is_file():
                dst = out / f.name
                shutil.copy2(f, dst)
                print(f"  -> {dst} ({dst.stat().st_size / 1e6:.2f} MB)")
    print("Dataset download complete.")


if __name__ == "__main__":
    main()
