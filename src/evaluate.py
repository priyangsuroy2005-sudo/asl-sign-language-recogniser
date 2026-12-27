import joblib
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, ConfusionMatrixDisplay
from train import get_splits, MODEL_PATH

PLOT_PATH = "models/confusion_matrix.png"


def main():
    model = joblib.load(MODEL_PATH)
    _, _, (X_test, y_test) = get_splits()

    pred = model.predict(X_test)
    labels = model.classes_
    cm = confusion_matrix(y_test, pred, labels=labels)

    pairs = []
    for i, true_label in enumerate(labels):
        for j, pred_label in enumerate(labels):
            if i != j and cm[i, j] > 0:
                pairs.append((int(cm[i, j]), true_label, pred_label))
    pairs.sort(reverse=True)

    print("Most confused (true -> predicted):")
    for count, t, p in pairs[:10]:
        print(f"  {t} -> {p}: {count}")
    if not pairs:
        print("  none")

    fig, ax = plt.subplots(figsize=(12, 12))
    ConfusionMatrixDisplay(cm, display_labels=labels).plot(ax=ax, cmap="Blues", colorbar=False)
    plt.tight_layout()
    plt.savefig(PLOT_PATH)
    print(f"Saved {PLOT_PATH}")


if __name__ == "__main__":
    main()