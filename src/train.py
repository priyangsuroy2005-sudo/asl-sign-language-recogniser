import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report
from preprocess import load_dataset, split_data, split_holdout_signer

MODEL_PATH = "models/model.pkl"
TEST_SIGNER = None  # set to e.g. "signer3" to test on a person the model never saw


def build_models():
    return {
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=42),
        "svm": make_pipeline(
            StandardScaler(),
            SVC(kernel="rbf", C=10, probability=True, random_state=42),
        ),
    }


def get_splits():
    X, y, sessions, signers = load_dataset()
    if TEST_SIGNER:
        return split_holdout_signer(X, y, sessions, signers, TEST_SIGNER)
    return split_data(X, y, sessions)


def main():
    (X_train, y_train), (X_val, y_val), (X_test, y_test) = get_splits()
    print(f"Train {len(y_train)} | Val {len(y_val)} | Test {len(y_test)}\n")

    best_name, best_model, best_acc = None, None, -1.0
    for name, model in build_models().items():
        model.fit(X_train, y_train)
        acc = accuracy_score(y_val, model.predict(X_val))
        print(f"{name}: validation accuracy {acc:.3f}")
        if acc > best_acc:
            best_name, best_model, best_acc = name, model, acc

    print(f"\nBest model: {best_name}")
    test_pred = best_model.predict(X_test)
    print(f"Test accuracy: {accuracy_score(y_test, test_pred):.3f}\n")
    print(classification_report(y_test, test_pred, zero_division=0))

    joblib.dump(best_model, MODEL_PATH)
    print(f"Saved {MODEL_PATH}")
    if TEST_SIGNER:
        print(f"\nNOTE: this model excludes '{TEST_SIGNER}'. Set TEST_SIGNER = None and retrain before using the app.")


if __name__ == "__main__":
    main()