import os
from collections import deque
import joblib
import numpy as np
import database
from landmarks import HandDetector, extract_landmarks, draw_landmarks
from preprocess import normalize
from sequence_preprocess import normalize_sequence, motion_amount, SEQ_LEN
from tts import speak, stop

MODEL_PATH = "models/model.pkl"
DYNAMIC_MODEL_PATH = "models/dynamic.pt"

CONF_THRESHOLD = 0.6
HOLD_FRAMES = 15

DYN_THRESHOLD = 0.8
MOTION_THRESHOLD = 0.5
COOLDOWN_FRAMES = 30
UNDO_WINDOW = 60

DYN_CONFIRM = 3
START_POSES_ALLOWED = {"J": {"I"}, "Z": {"D", "X"}}
START_WINDOW = 10


class Recognizer:
    def __init__(self, model_path=MODEL_PATH, logger=None):
        """logger(label, confidence) is called for every typed letter.
        Default: the local SQLite database (desktop app). The MERN version
        passes a function that sends the letter to the Express/MongoDB backend."""
        self.model = joblib.load(model_path)
        self.detector = HandDetector()
        if logger is None:
            database.init_db()
            logger = database.log_recognition
        self.log_recognition = logger
        self.text = ""

        self.dynamic_model = None
        self.dynamic_classes = []
        if os.path.exists(DYNAMIC_MODEL_PATH):
            from dynamic_model import load_dynamic_model
            self.dynamic_model, self.dynamic_classes = load_dynamic_model(DYNAMIC_MODEL_PATH)

        self.buffer = deque(maxlen=SEQ_LEN)
        self.static_hist = deque(maxlen=SEQ_LEN)
        self.dyn_streak = (None, 0)
        self.frame_idx = 0
        self.cooldown = 0
        self.last_static = None
        self._reset_hold()

    def _reset_hold(self):
        self.candidate = None
        self.count = 0
        self.locked = False

    def process(self, frame):
        self.frame_idx += 1
        if self.cooldown > 0:
            self.cooldown -= 1

        hand, _ = self.detector.detect(frame)
        letter, confidence, accepted = None, 0.0, None
        motion = 0.0

        if hand is None:
            self._reset_hold()
            self.buffer.clear()
            self.static_hist.clear()
            self.dyn_streak = (None, 0)
        else:
            draw_landmarks(frame, hand)
            raw = extract_landmarks(hand)
            self.buffer.append(raw)
            letter, confidence = self._predict_static(raw)
            self.static_hist.append(letter)

            if len(self.buffer) == SEQ_LEN:
                motion = motion_amount(self.buffer)

            if self.cooldown > 0:
                self._reset_hold()
            elif motion > MOTION_THRESHOLD:
                self._reset_hold()
                result = self._check_dynamic()
                if result:
                    letter, confidence = result
                    accepted = letter
            else:
                self.dyn_streak = (None, 0)
                accepted = self._update_hold(letter, confidence)

        return {
            "letter": letter,
            "confidence": confidence,
            "progress": min(self.count, HOLD_FRAMES) / HOLD_FRAMES,
            "accepted": accepted,
            "text": self.text,
            "motion": motion,
            "moving": motion > MOTION_THRESHOLD,
        }

    def _predict_static(self, raw):
        probs = self.model.predict_proba([normalize(raw)])[0]
        best = int(np.argmax(probs))
        return str(self.model.classes_[best]), float(probs[best])

    def _update_hold(self, letter, confidence):
        if confidence < CONF_THRESHOLD:
            self._reset_hold()
            return None
        if letter != self.candidate:
            self.candidate = letter
            self.count = 1
            self.locked = False
            return None

        self.count += 1
        if self.count >= HOLD_FRAMES and not self.locked:
            self.locked = True
            self._apply(letter)
            self.last_static = (letter, self.frame_idx)
            self.log_recognition(letter, confidence)
            return letter
        return None

    def _check_dynamic(self):
        if self.dynamic_model is None:
            return None
        import torch
        seq = normalize_sequence(self.buffer)
        with torch.no_grad():
            logits = self.dynamic_model(torch.tensor(seq[None], dtype=torch.float32))
            probs = torch.softmax(logits, dim=1)[0].numpy()
        best = int(np.argmax(probs))
        label = self.dynamic_classes[best]
        conf = float(probs[best])

        if label == "NONE" or conf < DYN_THRESHOLD or not self._start_pose_ok(label):
            self.dyn_streak = (None, 0)
            return None

        prev, n = self.dyn_streak
        n = n + 1 if prev == label else 1
        self.dyn_streak = (label, n)
        if n < DYN_CONFIRM:
            return None
        self.dyn_streak = (None, 0)

        self._undo_start_pose(label)
        self.text += label
        self.log_recognition(label, conf)
        self.buffer.clear()
        self.static_hist.clear()
        self.cooldown = COOLDOWN_FRAMES
        return label, conf

    def _start_pose_ok(self, label):
        allowed = START_POSES_ALLOWED.get(label)
        if not allowed:
            return True
        start = list(self.static_hist)[:START_WINDOW]
        return any(s in allowed for s in start)

    def _undo_start_pose(self, label):
        if self.last_static is None:
            return
        prev, idx = self.last_static
        recent = self.frame_idx - idx <= UNDO_WINDOW
        # The start pose may have been typed just before the motion (I before J,
        # D or X before Z); if so it was not meant as a letter, so remove it.
        if prev in START_POSES_ALLOWED.get(label, set()) and recent and self.text.endswith(prev):
            self.text = self.text[:-1]
        self.last_static = None

    def _apply(self, label):
        if label == "DEL":
            self.delete_last()
        elif label == "SPACE":
            self.add_space()
        else:
            self.text += label

    def add_space(self):
        if self.text and not self.text.endswith(" "):
            self.text += " "

    def delete_last(self):
        self.text = self.text[:-1]

    def clear(self):
        self.text = ""

    def speak_text(self):
        speak(self.text)

    def stop_speaking(self):
        stop()

    def save_sentence(self):
        sentence = self.text.strip()
        if not sentence:
            return None
        return database.save_sentence(sentence)

    def close(self):
        self.detector.close()