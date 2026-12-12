# Air Drawing – Hand Gesture Based Drawing System

A real-time air drawing application built with **Python, OpenCV, and MediaPipe**. This project allows users to draw, select colors, adjust brush thickness, and move existing strokes using hand gestures without touching a mouse or screen.

The system uses two hands to provide an interactive drawing experience:
- **Left Hand:** Controls the drawing tools.
- **Right Hand:** Handles drawing and moving strokes.

## Features

- **Real-Time Hand Tracking:** Detects and tracks up to two hands using MediaPipe.
- **Air Drawing:** Draws on a virtual canvas using the right hand.
- **Two-Hand Interaction:** Separates drawing and tool selection between the left and right hands.
- **Color Selection:** Supports three drawing colors:
  - Blue
  - Green
  - Red
- **Brush Thickness Control:** Increases or decreases the brush thickness.
- **Stroke Selection:** Selects the nearest existing stroke using a pinch gesture.
- **Stroke Movement:** Moves selected strokes by moving the pinched fingers.
- **Hand Landmark Visualization:** Displays hand landmarks and skeletal connections.
- **Movement Smoothing:** Reduces unwanted cursor movement and jitter.
- **Interactive Tool Panel:** Provides a visual interface for selecting drawing tools.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| OpenCV | Image processing, drawing, and camera handling |
| MediaPipe | Hand detection and landmark tracking |
| NumPy | Numerical operations and coordinate processing |
| Math | Distance calculations and geometric operations |

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Soheilsamandar/Drawing-with-hands.git
cd src
```

### 2. Install Dependencies

```bash
pip install opencv-python mediapipe numpy
```

### 3. Run the Application

```bash
python main.py
```

Replace `main.py` with the actual Python filename if it is different.

## Hand Gesture Controls

### Right Hand – Drawing and Moving

| Gesture | Action |
|---|---|
| Raise index and middle fingers | Draw on the canvas |
| Pinch thumb and index finger | Select or move a stroke |
| Release the pinch | Finish moving the selected stroke |

**Drawing:** Raise your index and middle fingers to start drawing. The application follows the index fingertip and creates a continuous stroke.

**Moving:** Bring your thumb and index finger together to select the nearest stroke. Keep the pinch gesture active and move your hand to reposition it.

### Left Hand – Tool Selection

| Gesture | Action |
|---|---|
| Raise index finger and lower middle finger | Activate tool selection |
| Hover over a color button | Select a drawing color |
| Hover over `+` | Increase brush thickness |
| Hover over `-` | Decrease brush thickness |

Hold your left index finger over a tool for a short moment to activate it.

## Keyboard Controls

| Key | Action |
|---|---|
| `Q` | Quit the application |
| `C` | Clear the canvas |

## Configuration

The main settings can be adjusted at the beginning of the source code.

| Parameter | Description | Default |
|---|---|---|
| `WIDTH` | Canvas width | 1280 |
| `HEIGHT` | Canvas height | 720 |
| `CAMERA_ID` | Camera device index | 0 |
| `SMOOTHING` | Hand movement smoothing factor | 0.55 |
| `PINCH_START` | Pinch activation threshold | 0.045 |
| `PINCH_END` | Pinch release threshold | 0.065 |
| `SELECT_DISTANCE` | Maximum stroke selection distance | 35 |
| `MOVE_GAIN` | Stroke movement multiplier | 1.2 |
| `TOOL_HOLD_FRAMES` | Frames required to activate a tool | 15 |
| `MIN_THICKNESS` | Minimum brush thickness | 1 |
| `MAX_THICKNESS` | Maximum brush thickness | 20 |

## How It Works

The application follows these main processing stages:

1. Capture frames from the webcam using OpenCV.
2. Flip the camera image horizontally.
3. Convert the image from BGR to RGB.
4. Detect hand landmarks using MediaPipe Hands.
5. Apply smoothing to hand landmark coordinates.
6. Identify the left and right hands.
7. Process hand gestures to determine the current interaction.
8. Draw new strokes or move existing strokes.
9. Render the hand skeleton, drawing canvas, and tool panel.
10. Display the final output in a real-time window.

## Requirements

- Python installed on your system.
- A working webcam.
- Two visible hands for full two-hand interaction.
- Sufficient lighting for reliable hand detection.

## Notes

- The application uses a virtual black canvas with a resolution of 1280 × 720.
- The drawing is maintained in memory while the application is running.
- The application does not currently include an image export or save feature.
- Hand tracking accuracy depends on lighting conditions and camera quality.

## License

This project is available for educational and research purposes.