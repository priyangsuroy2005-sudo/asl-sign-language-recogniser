import threading
import pyttsx3

_lock = threading.Lock()
_engine = None


def _speak(text):
    global _engine
    with _lock:
        try:
            import comtypes
            comtypes.CoInitialize()
        except ImportError:
            comtypes = None
        try:
            engine = pyttsx3.init()
            _engine = engine
            engine.say(text)
            engine.runAndWait()
            engine.stop()
        finally:
            _engine = None
            if comtypes:
                comtypes.CoUninitialize()


def speak(text):
    text = text.strip()
    if text:
        threading.Thread(target=_speak, args=(text,), daemon=True).start()


def stop():
    if _engine is not None:
        _engine.stop()