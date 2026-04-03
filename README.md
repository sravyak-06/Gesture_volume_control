# Gesture Volume Control

A real-time hand gesture recognition system that controls your computer's volume through simple hand gestures captured by your webcam.

## 📋 Project Overview

This project uses **Computer Vision** and **Machine Learning** to detect hand gestures and convert them into system volume controls. It combines:
- **Real-time hand detection** using MediaPipe
- **Web-based interface** built with Flask
- **System volume integration** for Windows machines
- **Live video feed** with gesture visualization

## 🎯 Key Domains

- **Computer Vision** - Video capture and hand gesture recognition
- **Machine Learning** - MediaPipe hand detection model
- **Web Development** - Flask-based web interface
- **System Integration** - Windows audio control via pycaw

## 🚀 Getting Started

### System Requirements

- **Python Version**: 3.10 or higher
- **Operating System**: Windows (for system volume control)
- **Hardware**: Webcam required

### Installation

1. **Clone or navigate to the project directory**:
   ```bash
   cd gesture_volume
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**:
   - **Windows (CMD)**:
     ```bash
     venv\Scripts\activate.bat
     ```
   - **Windows (PowerShell)**:
     ```bash
     venv\Scripts\Activate.ps1
     ```

4. **Install required dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## 📦 Dependencies

- **Flask** (3.0.3) - Web framework
- **OpenCV** (4.9.0.80) - Video processing
- **MediaPipe** (0.10.14) - Hand gesture detection
- **NumPy** (1.26.4) - Numerical operations
- **pycaw** (20240210) - System audio control
- **comtypes** (1.2.0) - COM interface for audio control

## 🎮 Running the Application

### Start the Application

```bash
python app.py
```

The application will start a Flask server and open a web interface for hand gesture detection and volume control.

### Access the Web Interface

Open your browser and go to:
```
http://localhost:5000
```

## 🖐️ How to Use

1. **Position yourself** in front of your webcam
2. **Show your hand** to the camera
3. **Pinch gesture** (thumb and index finger together):
   - Controls volume level based on hand distance
   - Closer distance = lower volume
   - Further distance = higher volume
4. **The system automatically adjusts** your computer's volume in real-time

## 📊 Features

- ✅ Real-time hand detection (up to 2 hands)
- ✅ Live video feed with gesture visualization
- ✅ FPS monitoring and performance metrics
- ✅ System volume synchronization
- ✅ Visual feedback and gesture classification
- ✅ Smooth volume transitions
- ✅ High detection confidence (75%+)
- ✅ Light/Dark theme support

## 📂 Project Structure

```
gesture_volume/
├── app.py                 # Main Flask application
├── volume.py              # Volume control utilities
├── m3.py                  # Milestone 3 implementation
├── m4.py                  # Milestone 4 implementation
├── milestone1.py          # Phase 1 development
├── milestone2.py          # Phase 2 development
├── test.py                # Testing module
├── requirements.txt       # Python dependencies
├── static/                # Static files (images, captures)
├── templates/             # HTML templates
│   ├── index.html         # Main interface
│   ├── index1.html        # Alternative views
│   ├── index2.html
│   ├── index3.html
│   └── index4.html
└── README.md              # This file
```

## 🔧 Configuration

### Camera Settings
- Resolution: 960x540
- Max Hands Detected: 2
- Detection Confidence: 75%
- Tracking Confidence: 80%

### Volume Settings
- **Minimum Volume**: -65.25 dB
- **Maximum Volume**: 0.0 dB
- Smooth interpolation between values

## ⚠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| Webcam not detected | Ensure webcam is connected and permissions are granted |
| System volume not changing | Verify pycaw is properly installed and Windows audio is available |
| Poor hand detection | Improve lighting and ensure your hand is clearly visible |
| Flask won't start | Check if port 5000 is available; ensure Python version is 3.10+ |

## 📝 Notes

- The application works best in well-lit environments
- Keep your hand within 30-100 cm of the webcam for optimal detection
- The system requires system audio privileges on Windows

## 🔗 Related Files

- [Volume Control Module](volume.py)
- [Test Suite](test.py)

---

**Last Updated**: April 2026
