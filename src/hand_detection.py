import time
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


def extract_landmarks(hand):
    features = []
    for lm in hand:
        features.extend([lm.x, lm.y, lm.z])
    return features


options = vision.HandLandmarkerOptions(
    base_options=python.BaseOptions(model_asset_path="models/hand_landmarker.task"),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
)
landmarker = vision.HandLandmarker.create_from_options(options)

cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break
    frame = cv2.flip(frame, 1)

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    timestamp_ms = int(time.time() * 1000)
    result = landmarker.detect_for_video(mp_image, timestamp_ms)

    if result.hand_landmarks:
        hand = result.hand_landmarks[0]
        handedness = result.handedness[0][0].category_name
        handedness = "Right" if handedness == "Left" else "Left"    
        features = extract_landmarks(hand)

        h, w, _ = frame.shape
        for lm in hand:  # CHANGED: use the stored hand
            cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 4, (0, 255, 0), -1)
        cv2.putText(frame, handedness, (10, 30),  # CHANGED: show Left/Right
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    cv2.imshow("Hand Detection", frame)

    key = cv2.waitKey(1) & 0xFF
    if key in (ord('q'), ord('Q')):  # CHANGED: works with Caps Lock too
        break
    if key in (ord('p'), ord('P')) and result.hand_landmarks:  # CHANGED
        print(len(features))
        print(features[:3])

cap.release()
cv2.destroyAllWindows()
landmarker.close()