import time
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

MODEL_PATH = "models/hand_landmarker.task"


def create_landmarker():
    options = vision.HandLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
    )
    return vision.HandLandmarker.create_from_options(options)


def extract_landmarks(hand):
    features = []
    for lm in hand:
        features.extend([lm.x, lm.y, lm.z])
    return features


def draw_landmarks(frame, hand):
    h, w, _ = frame.shape
    for lm in hand:
        cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 4, (0, 255, 0), -1)


class HandDetector:
    def __init__(self):
        self.landmarker = create_landmarker()
        self.last_ts = 0

    def detect(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        ts = max(int(time.monotonic() * 1000), self.last_ts + 1)
        self.last_ts = ts
        result = self.landmarker.detect_for_video(image, ts)

        if not result.hand_landmarks:
            return None, None

        hand = result.hand_landmarks[0]
        handedness = result.handedness[0][0].category_name
        handedness = "Right" if handedness == "Left" else "Left"
        return hand, handedness

    def close(self):
        self.landmarker.close()