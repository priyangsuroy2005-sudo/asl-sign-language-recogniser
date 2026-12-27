import queue
import cv2
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QImage


class VideoThread(QThread):
    frame_ready = pyqtSignal(QImage)
    state_ready = pyqtSignal(dict)
    sentence_saved = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, camera_index=0, initial_text=""):
        super().__init__()
        self.camera_index = camera_index
        self.initial_text = initial_text
        self.commands = queue.Queue()
        self._running = False

    def start_camera(self):
        self._running = True
        self.start()

    def stop(self):
        self._running = False
        self.wait()

    def send(self, command):
        self.commands.put(command)

    def run(self):
        from recognizer import Recognizer
        try:
            recognizer = Recognizer()
        except Exception as e:
            self.error.emit(f"Could not load the models: {e}")
            return
        recognizer.text = self.initial_text

        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            self.error.emit("Could not open the webcam. Is another app using it?")
            recognizer.close()
            return

        try:
            while self._running:
                self._handle_commands(recognizer)
                ret, frame = cap.read()
                if not ret:
                    self.error.emit("Lost connection to the webcam.")
                    break
                frame = cv2.flip(frame, 1)
                state = recognizer.process(frame)
                self.state_ready.emit(state)
                self.frame_ready.emit(self._to_qimage(frame))
        except Exception as e:
            self.error.emit(f"Recognition stopped unexpectedly: {e}")
        finally:
            cap.release()
            recognizer.close()

    def _handle_commands(self, recognizer):
        while not self.commands.empty():
            command = self.commands.get()
            if command == "space":
                recognizer.add_space()
            elif command == "delete":
                recognizer.delete_last()
            elif command == "clear":
                recognizer.clear()
            elif command == "speak":
                recognizer.speak_text()
            elif command == "stop_speech":
                recognizer.stop_speaking()
            elif command == "save":
                self.sentence_saved.emit(recognizer.save_sentence())

    @staticmethod
    def _to_qimage(frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        return QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
