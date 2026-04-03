from flask import Flask, render_template, Response, jsonify
import cv2
import mediapipe as mp
import math
import numpy as np
import pyautogui

app = Flask(__name__)

# ---------------- Mediapipe Setup ----------------
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

# ---------------- Camera ----------------
cap = cv2.VideoCapture(0)

# ---------------- Global Variables ----------------
distance_value = 0
volume_percent = 0
volume_history = []
running = True
last_volume = 0

# ---------------- Distance → Volume Mapping ----------------
def map_volume(distance):

    min_dist = 20
    max_dist = 200

    distance = max(min_dist, min(max_dist, distance))

    volume = np.interp(distance, [min_dist, max_dist], [0, 100])

    return int(volume)

# ---------------- Gesture Processing ----------------
def generate_frames():

    global distance_value, volume_percent, volume_history, running, last_volume

    while True:

        success, frame = cap.read()

        if not success:
            break

        frame = cv2.flip(frame,1)

        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(img_rgb)

        if results.multi_hand_landmarks and running:

            for handLms in results.multi_hand_landmarks:

                lm_list = []

                for id, lm in enumerate(handLms.landmark):

                    h, w, _ = frame.shape
                    cx, cy = int(lm.x*w), int(lm.y*h)

                    lm_list.append((id,cx,cy))

                if lm_list:

                    x1,y1 = lm_list[4][1],lm_list[4][2]   # thumb
                    x2,y2 = lm_list[8][1],lm_list[8][2]   # index

                    cv2.circle(frame,(x1,y1),10,(255,0,255),-1)
                    cv2.circle(frame,(x2,y2),10,(255,0,255),-1)

                    cv2.line(frame,(x1,y1),(x2,y2),(0,255,0),3)

                    distance_value = math.hypot(x2-x1,y2-y1)

                    volume_percent = map_volume(distance_value)

                    # Smooth system volume control
                    if volume_percent > last_volume + 3:
                        pyautogui.press("volumeup")

                    elif volume_percent < last_volume - 3:
                        pyautogui.press("volumedown")

                    last_volume = volume_percent

                    volume_history.append(volume_percent)

                    if len(volume_history) > 50:
                        volume_history.pop(0)

                    cv2.putText(frame,
                        f"Volume: {volume_percent}%",
                        (30,50),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0,255,0),
                        2)

                mp_draw.draw_landmarks(
                    frame,
                    handLms,
                    mp_hands.HAND_CONNECTIONS
                )

        ret, buffer = cv2.imencode('.jpg',frame)
        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n'+frame+b'\r\n')

# ---------------- Flask Routes ----------------

@app.route("/")
def index():
    return render_template("index3.html")

@app.route("/video")
def video():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route("/data")
def data():

    return jsonify({

        "distance": round(distance_value,2),
        "volume": volume_percent,
        "history": volume_history

    })

@app.route("/start")
def start():

    global running
    running = True
    return "started"

@app.route("/pause")
def pause():

    global running
    running = False
    return "paused"

if __name__ == "__main__":
    app.run(debug=True)