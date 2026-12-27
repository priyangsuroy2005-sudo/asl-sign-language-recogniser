import csv
import os
import cv2
from landmarks import HandDetector, extract_landmarks, draw_landmarks

LETTERS = list("ABCDEFGHIKLMNOPQRSTUVWXY")
GESTURES = ["SPACE", "DEL"]
VALID_LABELS = LETTERS + GESTURES
TARGET = 100
SAVE_EVERY = 3


def main():
    label = input(f"Label ({' '.join(VALID_LABELS)}): ").strip().upper()
    if label not in VALID_LABELS:
        print("Invalid label")
        return

    signer = input("Signer name (e.g. rupa, mom): ").strip().lower()
    if not signer.isalnum():
        print("Signer name must be letters/numbers only, no spaces")
        return

    session = input("Session number: ").strip()
    if not session.isdigit():
        print("Session must be a number")
        return

    os.makedirs("data", exist_ok=True)
    path = f"data/{label}_{signer}_s{session}.csv"
    if os.path.exists(path):
        print(f"{path} already exists, use a new session number")
        return

    header = ["label", "session", "signer", "handedness"]
    header += [f"{axis}{i}" for i in range(21) for axis in "xyz"]

    detector = HandDetector()
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Could not open the webcam. Is another app using it?")
        detector.close()
        return
    rows = []
    recording = False
    frame_count = 0

    while len(rows) < TARGET:
        ret, frame = cap.read()
        if not ret:
            break
        frame = cv2.flip(frame, 1)

        hand, handedness = detector.detect(frame)
        if hand is not None:
            draw_landmarks(frame, hand)
            if recording:
                frame_count += 1
                if frame_count % SAVE_EVERY == 0:
                    rows.append([label, session, signer, handedness] + extract_landmarks(hand))

        status = "REC" if recording else "SPACE to record"
        cv2.putText(frame, f"{label} | {signer} | {status} | {len(rows)}/{TARGET}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.imshow("Collect Data", frame)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord('q'), ord('Q')):
            break
        if key == 32:
            recording = not recording

    cap.release()
    cv2.destroyAllWindows()
    detector.close()

    if rows:
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(rows)
        print(f"Saved {len(rows)} samples to {path}")
    else:
        print("Nothing recorded")


if __name__ == "__main__":
    main()