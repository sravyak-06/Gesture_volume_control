from flask import Flask, render_template, Response, jsonify, request
import cv2
import mediapipe as mp
import math
import numpy as np
import time
import threading

# ---------------- WINDOWS SYSTEM VOLUME ----------------
SYSTEM_VOLUME_AVAILABLE = True
try:
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
except Exception:
    SYSTEM_VOLUME_AVAILABLE = False

app = Flask(__name__)

# ---------------- MEDIAPIPE SETUP ----------------
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,   # detect more than one hand
    min_detection_confidence=0.75,
    min_tracking_confidence=0.80
)

# ---------------- CAMERA ----------------
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)

camera_running = True

# ---------------- SYSTEM VOLUME SETUP ----------------
volume_interface = None
min_vol = -65.25
max_vol = 0.0

if SYSTEM_VOLUME_AVAILABLE:
    try:
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(
            IAudioEndpointVolume._iid_, CLSCTX_ALL, None
        )
        volume_interface = cast(interface, POINTER(IAudioEndpointVolume))
        volume_range = volume_interface.GetVolumeRange()
        min_vol = volume_range[0]
        max_vol = volume_range[1]
    except Exception:
        SYSTEM_VOLUME_AVAILABLE = False
        volume_interface = None

# ---------------- SHARED STATE ----------------
lock = threading.Lock()
prev_time = 0
theme_mode = "light"

volume_history = []
distance_history = []
MAX_HISTORY = 25

metrics = {
    "camera_status": "Active",
    "hands_detected": 0,
    "fps": 0,
    "model_status": "Loaded",
    "detection_confidence": 75,
    "tracking_confidence": 80,
    "max_hands": 2,
    "landmarks": 21,
    "connections": 20,
    "resolution": "960x540",
    "response_time": 0,
    "gesture": "No Hand",
    "gesture_color": "#64748b",
    "distance": 0,
    "distance_percent": 0,
    "volume": 0,
    "smoothed_volume": 0,
    "accuracy": 98,
    "feedback": "Show hand to the camera",
    "quality": "Waiting",
    "quality_color": "#94a3b8",
    "open_active": False,
    "pinch_active": False,
    "closed_active": False,
    "system_volume_available": SYSTEM_VOLUME_AVAILABLE,
    "volume_synced": SYSTEM_VOLUME_AVAILABLE,
    "volume_history": [],
    "distance_history": []
}


# ---------------- HELPER FUNCTIONS ----------------
def classify_gesture(distance):
    # Thresholds inspired by your reference UI
    if distance > 80:
        return "Open Hand", "#22c55e"
    elif 20 < distance <= 80:
        return "Pinch", "#f59e0b"
    else:
        return "Closed", "#ef4444"


def map_distance_to_volume(distance):
    # map from 0..100 finger distance to 0..100 volume
    return int(np.clip(np.interp(distance, [0, 100], [0, 100]), 0, 100))


def smooth_value(history_list, value, window=5):
    history_list.append(value)
    if len(history_list) > window:
        history_list.pop(0)
    return int(sum(history_list) / len(history_list))


def set_system_volume(percent):
    if not SYSTEM_VOLUME_AVAILABLE or volume_interface is None:
        return
    try:
        level = np.interp(percent, [0, 100], [min_vol, max_vol])
        volume_interface.SetMasterVolumeLevel(level, None)
    except Exception:
        pass


def draw_transparent_rect(frame, x1, y1, x2, y2, color, alpha=0.25):
    overlay = frame.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), color, -1)
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)


def generate_mapping_points():
    pts = []
    for d in range(0, 101, 5):
        v = map_distance_to_volume(d)
        pts.append({"distance": d, "volume": v})
    return pts


def generate_frames():
    global prev_time, camera_running

    while True:
        if not camera_running:
            pause_frame = np.zeros((540, 960, 3), dtype=np.uint8)
            pause_frame[:] = (235, 235, 235)

            cv2.putText(pause_frame, "Camera Paused", (340, 250),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (60, 60, 60), 3)
            cv2.putText(pause_frame, "Click Start Camera to resume", (300, 300),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (100, 100, 100), 2)

            ret, buffer = cv2.imencode('.jpg', pause_frame)
            frame_bytes = buffer.tobytes()

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            time.sleep(0.1)
            continue

        success, frame = cap.read()
        if not success:
            break

        process_start = time.time()

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        gesture = "No Hand"
        gesture_color = "#64748b"
        distance = 0
        volume = 0
        smoothed_volume = 0
        feedback = "Show hand to the camera"
        quality = "No Detection"
        quality_color = "#94a3b8"
        hands_detected = 0
        open_active = False
        pinch_active = False
        closed_active = False

        # top bar
        draw_transparent_rect(frame, 0, 0, 960, 42, (20, 20, 20), 0.65)
        cv2.putText(frame, "Integrated Gesture Volume Control Dashboard", (220, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 255, 255), 2)

        if results.multi_hand_landmarks:
            hands_detected = len(results.multi_hand_landmarks)

            # choose first hand for volume control, but draw all hands
            first_hand = results.multi_hand_landmarks[0]

            for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                mp_draw.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    mp_draw.DrawingSpec(color=(255, 0, 150), thickness=2, circle_radius=4),
                    mp_draw.DrawingSpec(color=(80, 180, 255), thickness=2)
                )

                h, w, _ = frame.shape
                thumb = hand_landmarks.landmark[4]
                index = hand_landmarks.landmark[8]

                x1, y1 = int(thumb.x * w), int(thumb.y * h)
                x2, y2 = int(index.x * w), int(index.y * h)

                cv2.circle(frame, (x1, y1), 8, (255, 0, 120), cv2.FILLED)
                cv2.circle(frame, (x2, y2), 8, (255, 0, 120), cv2.FILLED)
                cv2.line(frame, (x1, y1), (x2, y2), (255, 80, 80), 3)

                if idx == 0:
                    mid_x, mid_y = (x1 + x2) // 2, (y1 + y2) // 2
                    distance = int(math.hypot(x2 - x1, y2 - y1))
                    gesture, gesture_color = classify_gesture(distance)
                    volume = map_distance_to_volume(distance)
                    smoothed_volume = smooth_value(volume_history, volume, 5)

                    set_system_volume(smoothed_volume)

                    distance_history.append(distance)
                    if len(distance_history) > MAX_HISTORY:
                        distance_history.pop(0)

                    if gesture == "Open Hand":
                        feedback = "Open hand detected - higher volume region"
                        quality = "Good Detection"
                        quality_color = "#22c55e"
                        open_active = True
                    elif gesture == "Pinch":
                        feedback = "Pinch gesture detected - smooth volume adjustment"
                        quality = "Active Tracking"
                        quality_color = "#f59e0b"
                        pinch_active = True
                    else:
                        feedback = "Closed gesture detected - lower volume region"
                        quality = "Precise Control"
                        quality_color = "#ef4444"
                        closed_active = True

                    # measurement box
                    cv2.rectangle(frame, (mid_x - 32, mid_y - 22), (mid_x + 32, mid_y + 12), (30, 30, 30), -1)
                    cv2.putText(frame, f"{distance}px", (mid_x - 24, mid_y),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                    # gesture tag
                    cv2.rectangle(frame, (20, 60), (170, 100), (255, 102, 51), -1)
                    cv2.putText(frame, gesture, (34, 86),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 255, 255), 2)

                    # quality tag
                    cv2.rectangle(frame, (710, 60), (910, 100), (60, 180, 75), -1)
                    cv2.putText(frame, quality, (740, 86),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

            # on-frame stats
            cv2.putText(frame, f"Hands: {hands_detected}", (20, 130),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 40), 2)
            cv2.putText(frame, f"Distance: {distance}px", (20, 160),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 40), 2)
            cv2.putText(frame, f"Volume: {smoothed_volume}%", (20, 190),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 40), 2)

            # vertical volume bar
            cv2.rectangle(frame, (900, 140), (930, 430), (120, 120, 120), 2)
            fill_y = int(np.interp(smoothed_volume, [0, 100], [430, 140]))
            cv2.rectangle(frame, (900, fill_y), (930, 430), (0, 180, 255), -1)
            cv2.putText(frame, f"{smoothed_volume}%", (870, 455),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (40, 40, 40), 2)

        else:
            feedback = "No hand detected. Place one or both hands inside frame."
            quality = "Waiting"
            quality_color = "#94a3b8"

        # fps + response time
        current_time = time.time()
        fps = int(1 / (current_time - prev_time)) if prev_time != 0 else 0
        prev_time = current_time
        response_time = int((time.time() - process_start) * 1000)

        with lock:
            metrics["camera_status"] = "Active" if camera_running else "Paused"
            metrics["hands_detected"] = hands_detected
            metrics["fps"] = fps
            metrics["gesture"] = gesture
            metrics["gesture_color"] = gesture_color
            metrics["distance"] = distance
            metrics["distance_percent"] = min(distance, 100)
            metrics["volume"] = volume
            metrics["smoothed_volume"] = smoothed_volume
            metrics["response_time"] = response_time
            metrics["feedback"] = feedback
            metrics["quality"] = quality
            metrics["quality_color"] = quality_color
            metrics["open_active"] = open_active
            metrics["pinch_active"] = pinch_active
            metrics["closed_active"] = closed_active
            metrics["volume_synced"] = SYSTEM_VOLUME_AVAILABLE
            metrics["volume_history"] = volume_history[-15:]
            metrics["distance_history"] = distance_history[-15:]

        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


# ---------------- ROUTES ----------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route("/metrics")
def get_metrics():
    with lock:
        data = dict(metrics)
        data["mapping_points"] = generate_mapping_points()
        return jsonify(data)


@app.route("/start_camera", methods=["POST"])
def start_camera():
    global camera_running
    camera_running = True
    return jsonify({"status": "success", "message": "Camera started"})


@app.route("/stop_camera", methods=["POST"])
def stop_camera():
    global camera_running
    camera_running = False
    return jsonify({"status": "success", "message": "Camera stopped"})


@app.route("/toggle_theme", methods=["POST"])
def toggle_theme():
    global theme_mode
    data = request.get_json(silent=True) or {}
    requested_mode = data.get("mode", "light")
    theme_mode = requested_mode
    return jsonify({"theme": theme_mode})


@app.route("/status")
def status():
    return jsonify({
        "camera_running": camera_running,
        "system_volume_available": SYSTEM_VOLUME_AVAILABLE,
        "max_hands": 2
    })


if __name__ == "__main__":
    app.run(debug=True)