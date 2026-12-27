import glob
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

FEATURE_COLS = [f"{axis}{i}" for i in range(21) for axis in "xyz"]


def normalize(features):
    points = np.asarray(features, dtype=float).reshape(21, 3)
    points = points - points[0]
    scale = np.linalg.norm(points[9])
    if scale == 0:
        scale = 1.0
    points = points / scale
    return points[1:].flatten()


def load_dataset(data_dir="data"):
    files = sorted(glob.glob(f"{data_dir}/*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {data_dir}/")
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    if "signer" not in df.columns:
        df["signer"] = "unknown"
    raw = df[FEATURE_COLS].to_numpy(dtype=float)
    X = np.array([normalize(row) for row in raw])
    y = df["label"].to_numpy()
    sessions = df["session"].to_numpy()
    signers = df["signer"].to_numpy()
    return X, y, sessions, signers


def split_data(X, y, sessions, seed=42):
    unique = sorted(set(sessions))
    if len(unique) >= 3:
        test_s, val_s = unique[-1], unique[-2]
        train = ~np.isin(sessions, [test_s, val_s])
        val = sessions == val_s
        test = sessions == test_s
        print(f"Session split: train={unique[:-2]}, val={val_s}, test={test_s}")
        return (X[train], y[train]), (X[val], y[val]), (X[test], y[test])

    print("WARNING: fewer than 3 sessions, using random 70/15/15 split (accuracy will be inflated)")
    X_train, X_tmp, y_train, y_tmp = train_test_split(
        X, y, test_size=0.3, stratify=y, random_state=seed)
    X_val, X_test, y_val, y_test = train_test_split(
        X_tmp, y_tmp, test_size=0.5, stratify=y_tmp, random_state=seed)
    return (X_train, y_train), (X_val, y_val), (X_test, y_test)


def split_holdout_signer(X, y, sessions, signers, test_signer):
    test = signers == test_signer
    if not test.any():
        raise ValueError(f"No data for signer '{test_signer}'")
    print(f"Leave-one-signer-out: testing on '{test_signer}' ({test.sum()} samples)")
    (X_train, y_train), (X_val, y_val), _ = split_data(X[~test], y[~test], sessions[~test])
    return (X_train, y_train), (X_val, y_val), (X[test], y[test])