import glob
import os
import re
import numpy as np

SEQ_DIR = "data_seq"
SEQ_LEN = 45


def normalize_sequence(seq):
    pts = np.asarray(seq, dtype=np.float32).reshape(-1, 21, 3)
    origin = pts[0, 0]
    scale = np.linalg.norm(pts[0, 9] - pts[0, 0])
    if scale == 0:
        scale = 1.0
    pts = (pts - origin) / scale
    return pts.reshape(len(pts), 63)


def motion_amount(seq):
    pts = normalize_sequence(seq).reshape(-1, 21, 3)
    tips = pts[:, [8, 20], :2]
    return float(np.max(np.linalg.norm(tips - tips[0], axis=2)))


def load_sequences(seq_dir=SEQ_DIR):
    X, y, sessions = [], [], []
    for path in sorted(glob.glob(f"{seq_dir}/*.npy")):
        match = re.match(r"([A-Z]+)_([a-z0-9]+)_s(\d+)\.npy$", os.path.basename(path))
        if not match:
            print(f"Skipping {path} (name doesn't match LABEL_signer_sN.npy)")
            continue
        label, session = match.group(1), int(match.group(3))
        for seq in np.load(path):
            X.append(normalize_sequence(seq))
            y.append(label)
            sessions.append(session)
    if not X:
        raise FileNotFoundError(f"No .npy files found in {seq_dir}/")
    return np.array(X), np.array(y), np.array(sessions)