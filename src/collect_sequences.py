import os
import cv2
import numpy as np
from landmarks import HandDetector, extract_landmarks, draw_landmarks
from sequence_preprocess import SEQ_LEN

TARGETS = {"J": 50, "Z": 50, "NONE": 100}
OUT_DIR = "data_seq"


def main():
    label = input(f"Label ({' '.join(TARGETS)}): ").strip().upper()
    if label not in TARGETS:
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

    os.makedirs(OUT_DIR, exist_ok=True)
    path = f"{OUT_DIR}/{label}_{signer}_s{session}.npy"
    if os.path.exists(path):
        print(f"{path} already exists, use a new session number")
        return

    target = TARGETS[label]
    detector = HandDetector()
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Could not open the webcam. Is another app using it?")
        detector.close()
        return
    sequences = []
    current = []
    recording = False
    message = ""

    while len(sequences) < target:
        ret, frame = cap.read()
        if not ret:
            break
        frame = cv2.flip(frame, 1)

        hand, _ = detector.detect(frame)
        if hand is not None:
            draw_landmarks(frame, hand)

        if recording:
            if hand is None:
                current = []
                recording = False
                message = "Hand lost - clip discarded"
            else:
                current.append(extract_landmarks(hand))
                if len(current) == SEQ_LEN:
                    sequences.append(current)
                    current = []
                    recording = False
                    message = "Saved clip"

        status = "REC" if recording else "SPACE = record one clip"
        cv2.putText(frame, f"{label} | {signer} | {status} | {len(sequences)}/{target}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.putText(frame, message, (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        bar = int(200 * len(current) / SEQ_LEN)
        cv2.rectangle(frame, (10, 75), (10 + bar, 90), (0, 0, 255), -1)
        cv2.imshow("Collect Sequences", frame)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord('q'), ord('Q')):
            break
        if key == 32 and not recording:
            recording = True
            current = []
            message = ""

    cap.release()
    cv2.destroyAllWindows()
    detector.close()

    if sequences:
        data = np.array(sequences, dtype=np.float32)
        np.save(path, data)
        print(f"Saved {data.shape} to {path}")
    else:
        print("Nothing recorded")


if __name__ == "__main__":
    main()