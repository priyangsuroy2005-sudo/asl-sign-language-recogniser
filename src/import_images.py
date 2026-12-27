"""Convert a folder of ASL letter photos into landmark CSVs (same format as collect_data.py).

Usage examples (run from the project root):
    python src/import_images.py path/to/dataset --signer surrey1
    python src/import_images.py path/to/dataset5 --signer-dirs --prefix surrey --pattern "color_*"
"""
import argparse
import csv
import os
import random
from collections import Counter
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from landmarks import MODEL_PATH, extract_landmarks

STATIC_LETTERS = set("ABCDEFGHIKLMNOPQRSTUVWXY")
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}
HEADER = ["label", "session", "signer", "handedness"] + [f"{a}{i}" for i in range(21) for a in "xyz"]


def create_image_landmarker():
    options = vision.HandLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=vision.RunningMode.IMAGE,
        num_hands=1,
        min_hand_detection_confidence=0.3,
    )
    return vision.HandLandmarker.create_from_options(options)


def prepare(img, pad, min_side, flip):
    if flip:
        img = cv2.flip(img, 1)
    h, w = img.shape[:2]
    if pad > 0:
        p = int(max(h, w) * pad)
        img = cv2.copyMakeBorder(img, p, p, p, p, cv2.BORDER_REPLICATE)
    h, w = img.shape[:2]
    if min(h, w) < min_side:
        s = min_side / min(h, w)
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_CUBIC)
    return img


def letter_of(path):
    for part in reversed(path.parts[:-1]):
        if len(part) == 1 and part.isalpha():
            return part.upper()
    return None


def collect_jobs(root, signer, signer_dirs, prefix, pattern):
    jobs = []
    if signer_dirs:
        for d in sorted(p for p in root.iterdir() if p.is_dir()):
            name = (prefix + d.name).lower()
            jobs += [(f, name) for f in sorted(d.rglob(pattern)) if f.suffix.lower() in IMAGE_EXTS]
    else:
        jobs = [(f, signer) for f in sorted(root.rglob(pattern)) if f.suffix.lower() in IMAGE_EXTS]
    return jobs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", help="dataset folder; images must sit inside a folder named after their letter (A/, b/, ...)")
    ap.add_argument("--signer", help="signer name for all images (letters/numbers only)")
    ap.add_argument("--signer-dirs", action="store_true", help="each top-level subfolder of root is a different signer")
    ap.add_argument("--prefix", default="", help="prefix added to signer names from --signer-dirs, e.g. surrey")
    ap.add_argument("--session", default="1")
    ap.add_argument("--pattern", default="*", help='filename filter, e.g. "color_*" to skip depth images')
    ap.add_argument("--max-per-letter", type=int, default=300, help="cap per letter per signer (0 = no cap)")
    ap.add_argument("--no-flip", action="store_true", help="do not mirror images (only if the photos are already mirrored)")
    ap.add_argument("--pad", type=float, default=0.3, help="border added around tight hand crops so MediaPipe finds the hand")
    ap.add_argument("--min-side", type=int, default=256, help="upscale small images to at least this size")
    ap.add_argument("--keep-left", action="store_true", help="keep left-hand images (skipped by default)")
    args = ap.parse_args()

    root = Path(args.root)
    if not root.is_dir():
        ap.error(f"{root} is not a folder")
    if not args.signer_dirs and (not args.signer or not args.signer.isalnum()):
        ap.error("give --signer NAME (letters/numbers only) or use --signer-dirs")
    if not args.session.isdigit():
        ap.error("--session must be a number")

    jobs = collect_jobs(root, (args.signer or "").lower(), args.signer_dirs, args.prefix.lower(), args.pattern)
    random.seed(42)
    random.shuffle(jobs)
    print(f"Found {len(jobs)} images")

    rows = {}
    taken = Counter()
    skipped = Counter()
    landmarker = create_image_landmarker()
    try:
        for i, (path, signer) in enumerate(jobs, 1):
            if not signer.isalnum():
                skipped["bad signer name"] += 1
                continue
            letter = letter_of(path)
            if letter not in STATIC_LETTERS:
                skipped["not a static letter (or J/Z)"] += 1
                continue
            if args.max_per_letter and taken[(letter, signer)] >= args.max_per_letter:
                skipped["over per-letter cap"] += 1
                continue
            img = cv2.imread(str(path))
            if img is None:
                skipped["unreadable file"] += 1
                continue
            img = prepare(img, args.pad, args.min_side, flip=not args.no_flip)
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
            if not result.hand_landmarks:
                skipped["no hand detected"] += 1
                continue
            handedness = result.handedness[0][0].category_name
            handedness = "Right" if handedness == "Left" else "Left"
            if handedness != "Right" and not args.keep_left:
                skipped["left hand"] += 1
                continue
            rows.setdefault((letter, signer), []).append(
                [letter, args.session, signer, handedness] + extract_landmarks(result.hand_landmarks[0]))
            taken[(letter, signer)] += 1
            if i % 500 == 0:
                print(f"  processed {i}/{len(jobs)}")
    finally:
        landmarker.close()

    os.makedirs("data", exist_ok=True)
    written = 0
    for (letter, signer), data in sorted(rows.items()):
        path = f"data/{letter}_{signer}_s{args.session}.csv"
        if os.path.exists(path):
            print(f"SKIP {path} already exists (use another --session)")
            continue
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(HEADER)
            w.writerows(data)
        written += len(data)

    print(f"\nSaved {written} samples in {len(rows)} files")
    for signer in sorted({s for _, s in rows}):
        per = {l: len(d) for (l, s), d in rows.items() if s == signer}
        print(f"  {signer}: {len(per)} letters, {sum(per.values())} samples, smallest letter = {min(per.values())}")
    if skipped:
        print("Skipped:")
        for reason, n in skipped.most_common():
            print(f"  {reason}: {n}")


if __name__ == "__main__":
    main()