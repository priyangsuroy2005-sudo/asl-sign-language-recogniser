import queue
import sys
import threading
import cv2
from recognizer import Recognizer


def empty_state(text=""):
    return {
        "letter": None, "confidence": 0.0, "progress": 0.0, "accepted": None,
        "text": text, "motion": 0.0, "moving": False,
    }


def open_camera(index):
    """Open the webcam, trying the backends that work best on each OS.

    On Windows the default backend (MSMF) is slow to start and often fails to open
    a camera that DirectShow opens instantly, so try DirectShow first.
    """
    backends = [cv2.CAP_DSHOW, cv2.CAP_ANY] if sys.platform == "win32" else [cv2.CAP_ANY]
    for backend in backends:
        cap = cv2.VideoCapture(index, backend)
        if cap.isOpened():
            ok, _ = cap.read()
            if ok:
                return cap
        cap.release()
    return None


class CameraWorker:
    def __init__(self, camera_index=0, logger=None):
        self.camera_index = camera_index
        self.logger = logger          # passed to Recognizer: where typed letters are logged
        self.commands = queue.Queue()
        self.lock = threading.Lock()
        self.thread = None
        self.running = False
        self.jpeg = None
        self.text = ""                # kept across Stop/Start so unsaved text is not lost
        self.state = empty_state()
        self.error = None

    def start(self):
        if self.running:
            return
        with self.lock:
            self.error = None
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=5)
            self.thread = None
        with self.lock:
            self.jpeg = None
            self.state = empty_state(self.text)

    def send(self, command):
        self.commands.put(command)

    def get_state(self):
        with self.lock:
            return {**self.state, "running": self.running, "error": self.error}

    def get_jpeg(self):
        with self.lock:
            return self.jpeg

    def _set_error(self, message):
        with self.lock:
            self.error = message

    def _run(self):
        try:
            recognizer = Recognizer(logger=self.logger)
        except Exception as e:
            self._set_error(f"Could not load the models: {e}")
            self.running = False
            return
        recognizer.text = self.text

        cap = open_camera(self.camera_index)
        if cap is None:
            self._set_error("Could not open the webcam. Is another app using it?")
            recognizer.close()
            self.running = False
            return

        try:
            while self.running:
                while not self.commands.empty():
                    command = self.commands.get()
                    if command == "space":
                        recognizer.add_space()
                    elif command == "delete":
                        recognizer.delete_last()
                    elif command == "clear":
                        recognizer.clear()

                ret, frame = cap.read()
                if not ret:
                    self._set_error("Lost connection to the webcam.")
                    break
                frame = cv2.flip(frame, 1)
                state = recognizer.process(frame)
                ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])

                with self.lock:
                    self.state = state
                    self.text = state["text"]
                    if ok:
                        self.jpeg = buffer.tobytes()
        except Exception as e:
            # Without this, a crash would stop the thread silently and the page would freeze.
            self._set_error(f"Recognition stopped unexpectedly: {e}")
        finally:
            cap.release()
            recognizer.close()
            self.running = False
