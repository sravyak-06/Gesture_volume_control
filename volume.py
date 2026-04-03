import cv2
import mediapipe as mp
import numpy as np
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

# -------------------- MediaPipe Setup --------------------
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)
mp_draw = mp.solutions.drawing_utils

# -------------------- Audio Setup (pycaw) --------------------
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(
    IAudioEndpointVolume._iid_,
    CLSCTX_ALL,
    None
)
volume_ctrl = cast(interface, POINTER(IAudioEndpointVolume))
min_vol, max_vol, _ = volume_ctrl.GetVolumeRange()

# -------------------- Webcam Setup --------------------
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("❌ Camera not detected")
    exit()

# -------------------- Main Loop --------------------
while True:
    success, img = cap.read()
    if not success:
        break

    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    vol_percent = 0  # default if no hand detected

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            lm_list = []
            h, w, _ = img.shape

            for lm in hand_landmarks.landmark:
                cx, cy = int(lm.x * w), int(lm.y * h)
                lm_list.append((cx, cy))

            # Thumb tip (4) & Index finger tip (8)
            x1, y1 = lm_list[4]
            x2, y2 = lm_list[8]

            # Distance between fingers
            distance = np.hypot(x2 - x1, y2 - y1)

            # Clamp distance
            distance = np.clip(distance, 30, 200)

            # Map distance to volume
            vol = np.interp(distance, [30, 200], [min_vol, max_vol])
            volume_ctrl.SetMasterVolumeLevel(vol, None)

            # Convert volume to percentage
            vol_percent = np.interp(distance, [30, 200], [0, 100])

            # Draw finger visuals
            cv2.circle(img, (x1, y1), 10, (255, 0, 0), -1)
            cv2.circle(img, (x2, y2), 10, (255, 0, 0), -1)
            cv2.line(img, (x1, y1), (x2, y2), (0, 255, 0), 3)

            mp_draw.draw_landmarks(
                img, hand_landmarks, mp_hands.HAND_CONNECTIONS
            )

    # -------------------- Volume Bar UI --------------------
    cv2.rectangle(img, (50, 150), (85, 400), (0, 255, 0), 3)  # Outline
    bar_height = int(np.interp(vol_percent, [0, 100], [400, 150]))
    cv2.rectangle(img, (50, bar_height), (85, 400), (0, 255, 0), -1)

    # Volume percentage text
    cv2.putText(
        img,
        f'{int(vol_percent)} %',
        (40, 450),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        3
    )

    cv2.imshow("Gesture Volume Control", img)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# -------------------- Cleanup --------------------
cap.release()
cv2.destroyAllWindows()
