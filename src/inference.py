import cv2
from recognizer import Recognizer, CONF_THRESHOLD


def draw_overlay(frame, state):
    h, w, _ = frame.shape
    if state["letter"]:
        color = (0, 255, 0) if state["confidence"] >= CONF_THRESHOLD else (0, 165, 255)
        cv2.putText(frame, f"{state['letter']} {state['confidence']:.0%}", (10, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, color, 3)

    bar = int(200 * state["progress"])
    cv2.rectangle(frame, (10, 70), (10 + bar, 85), (0, 255, 0), -1)

    cv2.rectangle(frame, (0, h - 60), (w, h), (0, 0, 0), -1)
    cv2.putText(frame, state["text"][-25:], (10, h - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
    motion_color = (0, 0, 255) if state["moving"] else (200, 200, 200)
    cv2.putText(frame, f"motion {state['motion']:.2f}", (w - 230, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, motion_color, 2)


def main():
    recognizer = Recognizer()
    cap = cv2.VideoCapture(0)
    print("Keys: SPACE=space  BACKSPACE=delete  C=clear  S=speak  ENTER=save  H=saved sentences  Q=quit")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.flip(frame, 1)

            state = recognizer.process(frame)
            draw_overlay(frame, state)
            cv2.imshow("Sign Language Recognition", frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord('q'), ord('Q')):
                break
            elif key == 32:
                recognizer.add_space()
            elif key == 8:
                recognizer.delete_last()
            elif key in (ord('c'), ord('C')):
                recognizer.clear()
            elif key in (ord('s'), ord('S')):
                recognizer.speak_text()
            elif key == 13:
                sentence_id = recognizer.save_sentence()
                print(f"Saved sentence #{sentence_id}" if sentence_id else "Nothing to save")
            elif key in (ord('h'), ord('H')):
                import database
                for row in database.get_sentences()[:10]:
                    print(f"#{row['id']} [{row['created_at']}] {row['text']}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        recognizer.close()


if __name__ == "__main__":
    main()