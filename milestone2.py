from flask import Flask, render_template, Response, request, jsonify
import cv2
import mediapipe as mp
import time
import math

app = Flask(__name__)

# ---------------- GLOBAL VARIABLES ----------------
camera = None
camera_running = False

detection_conf = 0.7
tracking_conf = 0.7
max_hands = 2

current_hands = 0
current_fps = 0
gesture_distance = 0
gesture_state = "None"

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = None


# ---------------- INIT MEDIAPIPE ----------------
def init_mediapipe():
    global hands
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=max_hands,
        min_detection_confidence=detection_conf,
        min_tracking_confidence=tracking_conf
    )


# ---------------- GESTURE CLASSIFICATION ----------------
def classify_gesture(distance):
    if distance > 80:
        return "Open Hand"
    elif 20 < distance <= 80:
        return "Pinch"
    else:
        return "Closed"


# ---------------- VIDEO STREAM ----------------
def generate_frames():
    global camera_running, camera
    global current_hands, current_fps, gesture_distance, gesture_state

    prev_time = 0

    while camera_running:
        success, frame = camera.read()
        if not success:
            break

        frame = cv2.resize(frame, (720, 540))
        frame = cv2.flip(frame, 1)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        current_hands = 0
        gesture_distance = 0

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                current_hands += 1

                # ---- THUMB INDEX DISTANCE ----
                h, w, _ = frame.shape
                thumb = hand_landmarks.landmark[4]
                index = hand_landmarks.landmark[8]

                x1, y1 = int(thumb.x*w), int(thumb.y*h)
                x2, y2 = int(index.x*w), int(index.y*h)

                gesture_distance = int(math.hypot(x2-x1, y2-y1))
                gesture_state = classify_gesture(gesture_distance)

                # draw measurement line
                cv2.line(frame, (x1,y1), (x2,y2), (255,0,255), 2)

                # ---- CAMERA OVERLAY (REQUESTED) ----
                cv2.putText(frame, f'Distance: {gesture_distance}', (20, 80),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 0, 255), 2)

                cv2.putText(frame, f'Gesture: {gesture_state}', (20, 120),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

        # FPS
        curr_time = time.time()
        current_fps = int(1/(curr_time-prev_time+0.0001))
        prev_time = curr_time

        cv2.putText(frame, f'Hands:{current_hands}', (20,40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)

        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')


# ---------------- ROUTES ----------------

@app.route('/')
def index():
    return render_template('index2.html')


@app.route('/video')
def video():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/start_camera', methods=['POST'])
def start_camera():
    global camera, camera_running
    if not camera_running:
        camera = cv2.VideoCapture(0)
        camera_running = True
        init_mediapipe()
    return jsonify({"status":"started"})


@app.route('/stop_camera', methods=['POST'])
def stop_camera():
    global camera_running, camera
    camera_running = False
    if camera:
        camera.release()
    return jsonify({"status":"stopped"})


@app.route('/gesture_data')
def gesture_data():
    return jsonify({
        "distance": gesture_distance,
        "state": gesture_state,
        "hands": current_hands,
        "fps": current_fps
    })


if __name__ == '__main__':
    app.run(debug=True)