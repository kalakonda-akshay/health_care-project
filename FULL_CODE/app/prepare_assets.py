#!/usr/bin/env python3
"""Copy everything the phone app bundles into app/assets/ (run once before `flutter build apk`).

  shared/rules.json, shared/sections.json  -> assets/data/   (same files the Python brain loads)
  visit_list.json                          -> assets/data/   (made by brain/visit_list.py --app-json)
  models/litert/*.task (Qwen2.5-0.5B)      -> assets/model/  (bundled in the APK; no download on the phone)

Get the model first with:  python download_models.py   (it is also fetched from huggingface.co/litert-community)
"""
import shutil
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
FULL = APP.parent
PACK = FULL.parent
DATA = APP / "assets" / "data"
MODEL = APP / "assets" / "model"
TASK = "Qwen2.5-0.5B-Instruct_multi-prefill-seq_q8_ekv1280.task"


def main() -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    MODEL.mkdir(parents=True, exist_ok=True)
    for n in ("rules.json", "sections.json"):
        shutil.copy2(FULL / "shared" / n, DATA / n)
    subprocess.run([sys.executable, str(FULL / "brain" / "visit_list.py"),
                    "--register", str(PACK / "data" / "household_register.csv"),
                    "--out", str(APP / "assets" / "_visit_list_check.csv"),
                    "--today", "2026-10-26",
                    "--app-json", str(DATA / "visit_list.json")], check=True)
    (APP / "assets" / "_visit_list_check.csv").unlink(missing_ok=True)
    src = PACK / "models" / "litert" / TASK
    if not src.exists():
        print(f"MODEL MISSING: {src}\nThe app will still build and run in lite mode (protocol cards only) but "
              "without the bundled model it will not do the on-device rewording.")
        return 1
    dst = MODEL / TASK
    if not dst.exists() or dst.stat().st_size != src.stat().st_size:
        print("copying model (~547 MB)...")
        shutil.copy2(src, dst)
    print("assets ready:", sorted(p.name for p in DATA.iterdir()), dst.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
