import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from preprocess import split_data
from sequence_preprocess import load_sequences, SEQ_LEN
from dynamic_model import SignLSTM, DYNAMIC_MODEL_PATH

EPOCHS = 80
BATCH_SIZE = 16
LR = 1e-3


def augment(xb):
    scale = torch.empty(len(xb), 1, 1).uniform_(0.9, 1.1)
    noise = torch.randn_like(xb) * 0.02
    return xb * scale + noise


def predict(model, X):
    model.eval()
    with torch.no_grad():
        logits = model(torch.tensor(X, dtype=torch.float32))
    return logits.argmax(dim=1).numpy()


def main():
    torch.manual_seed(42)
    X, y, sessions = load_sequences()
    classes = sorted(str(c) for c in set(y))
    class_to_idx = {c: i for i, c in enumerate(classes)}
    y_idx = np.array([class_to_idx[c] for c in y])

    (X_train, y_train), (X_val, y_val), (X_test, y_test) = split_data(X, y_idx, sessions)
    print(f"Classes: {classes}")
    print(f"Train {len(y_train)} | Val {len(y_val)} | Test {len(y_test)}\n")

    loader = DataLoader(
        TensorDataset(torch.tensor(X_train, dtype=torch.float32),
                      torch.tensor(y_train, dtype=torch.long)),
        batch_size=BATCH_SIZE, shuffle=True,
    )

    model = SignLSTM(num_classes=len(classes))
    optimizer = torch.optim.Adam(model.parameters(), lr=LR)
    loss_fn = nn.CrossEntropyLoss()

    best_acc, best_state = -1.0, None
    for epoch in range(1, EPOCHS + 1):
        model.train()
        total_loss = 0.0
        for xb, yb in loader:
            optimizer.zero_grad()
            loss = loss_fn(model(augment(xb)), yb)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(xb)

        val_acc = accuracy_score(y_val, predict(model, X_val))
        if val_acc > best_acc:
            best_acc = val_acc
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        if epoch % 10 == 0:
            print(f"epoch {epoch:3d} | loss {total_loss / len(y_train):.4f} | val acc {val_acc:.3f}")

    model.load_state_dict(best_state)
    test_pred = predict(model, X_test)
    print(f"\nBest val acc: {best_acc:.3f}")
    print(f"Test accuracy: {accuracy_score(y_test, test_pred):.3f}\n")
    labels = list(range(len(classes)))
    print(classification_report(y_test, test_pred, labels=labels,
                                target_names=classes, zero_division=0))
    print("Confusion matrix (rows = true, cols = predicted):")
    print(classes)
    print(confusion_matrix(y_test, test_pred, labels=labels))

    torch.save({"state_dict": model.state_dict(), "classes": classes,
                "seq_len": SEQ_LEN}, DYNAMIC_MODEL_PATH)
    print(f"\nSaved {DYNAMIC_MODEL_PATH}")


if __name__ == "__main__":
    main()