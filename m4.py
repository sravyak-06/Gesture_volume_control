from flask import Flask, render_template, Response, jsonify
import cv2
import mediapipe as mp
import math
import time

app = Flask(__name__)

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

cap = cv2.VideoCapture(0)

camera_active = True

gesture = "None"
distance = 0
volume = 0
accuracy = 98
response_time = 15
feedback = "Show hand to camera"


def generate_frames():

    global gesture, distance, volume, camera_active, feedback

    while True:

        if not camera_active:
            time.sleep(0.1)
            continue

        success, frame = cap.read()
        if not success:
            break

        frame = cv2.flip(frame, 1)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        if results.multi_hand_landmarks:

            for hand_landmarks in results.multi_hand_landmarks:

                h, w, c = frame.shape
                lm = hand_landmarks.landmark

                x1 = int(lm[4].x * w)
                y1 = int(lm[4].y * h)

                x2 = int(lm[8].x * w)
                y2 = int(lm[8].y * h)

                cv2.circle(frame, (x1, y1), 10, (255, 0, 255), -1)
                cv2.circle(frame, (x2, y2), 10, (255, 0, 255), -1)

                cv2.line(frame, (x1, y1), (x2, y2), (255, 0, 255), 2)

                distance = int(math.hypot(x2 - x1, y2 - y1))

                # Gesture classification

                if distance > 80:
                    gesture = "Open Hand"
                    feedback = "Maximum Volume Gesture"

                elif 20 < distance <= 80:
                    gesture = "Pinch"
                    feedback = "Good Gesture Control"

                else:
                    gesture = "Closed"
                    feedback = "Hand Too Close"

                volume = int((distance / 200) * 100)
                volume = max(0, min(100, volume))

                mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                # Overlay text on camera

                cv2.putText(frame, f'Gesture: {gesture}', (20, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

                cv2.putText(frame, f'Feedback: {feedback}', (20, 80),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)

        else:

            gesture = "None"
            feedback = "Show Hand To Camera"

        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')


@app.route('/')
def index():
    return render_template("index4.html")


@app.route('/video')
def video():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/data')
def data():
    return jsonify({
        "gesture": gesture,
        "distance": distance,
        "volume": volume,
        "accuracy": accuracy,
        "response": response_time,
        "feedback": feedback
    })


@app.route('/start')
def start_camera():
    global camera_active
    camera_active = True
    return "Camera Started"


@app.route('/pause')
def pause_camera():
    global camera_active
    camera_active = False
    return "Camera Paused"


if __name__ == "__main__":
    app.run(debug=True)