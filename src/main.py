import cv2
import mediapipe as mp
import numpy as np
import math

# -------------------------------
# Main settings
# -------------------------------

WIDTH = 1280
HEIGHT = 720

CAMERA_ID = 0

SMOOTHING = 0.55

PINCH_START = 0.045
PINCH_END = 0.065

SELECT_DISTANCE = 35
MOVE_GAIN = 1.2

TOOL_HOLD_FRAMES = 15

MIN_THICKNESS = 1
MAX_THICKNESS = 20

# Colors (BGR)
BLACK = (0, 0, 0)
BLUE = (255, 100, 0)
LIGHT_BLUE = (255, 200, 100)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (0, 0, 255)

COLORS = {"BLUE": BLUE, "GREEN": GREEN, "RED": RED}

current_color = BLUE
current_thickness = 4

SKELETON_THICKNESS = 2


# -------------------------------
# Tool panel settings
# -------------------------------

PANEL_X = 20
PANEL_Y = 20
PANEL_WIDTH = 320
PANEL_HEIGHT = 145

COLOR_BUTTONS = {"BLUE": (55, 95), "GREEN": (115, 95), "RED": (175, 95)}

PLUS_BUTTON = (235, 95)
MINUS_BUTTON = (290, 95)

BUTTON_RADIUS = 21


# -------------------------------
# Initialize MediaPipe
# -------------------------------

mp_hands = mp.solutions.hands

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    model_complexity=1,
    min_detection_confidence=0.85,
    min_tracking_confidence=0.85,
)


# -------------------------------
# Initialize camera
# -------------------------------

cap = cv2.VideoCapture(CAMERA_ID)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)


# -------------------------------
# Main variables
# -------------------------------

strokes = []

current_stroke = None
selected_stroke_index = None

drawing = False
pinching = False

previous_position = None

smoothed_hands = {}

left_cursor_position = None

hover_target = None
hover_frames = 0
activated_target = None


# -------------------------------
# Smooth hand movement
# -------------------------------


def smooth_landmarks(label, new_landmarks):

    if label not in smoothed_hands:
        smoothed_hands[label] = np.array(new_landmarks)

    else:
        old = smoothed_hands[label]

        smoothed_hands[label] = SMOOTHING * old + (1 - SMOOTHING) * np.array(
            new_landmarks
        )

    return smoothed_hands[label]


# -------------------------------
# Convert hand coordinates
# -------------------------------


def get_screen_position(landmark):

    x = int(landmark[0] * WIDTH)
    y = int(landmark[1] * HEIGHT)

    x = np.clip(x, 0, WIDTH - 1)
    y = np.clip(y, 0, HEIGHT - 1)

    return int(x), int(y)


# -------------------------------
# Calculate distance
# -------------------------------


def distance(p1, p2):

    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


# -------------------------------
# Calculate point to line distance
# -------------------------------


def point_to_segment_distance(point, a, b):

    px, py = point
    ax, ay = a
    bx, by = b

    dx = bx - ax
    dy = by - ay

    if dx == 0 and dy == 0:
        return distance(point, a)

    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)

    t = max(0, min(1, t))

    nearest_x = ax + t * dx
    nearest_y = ay + t * dy

    return math.hypot(px - nearest_x, py - nearest_y)


# -------------------------------
# Find the closest stroke
# -------------------------------


def find_nearest_stroke(position):

    nearest_index = None
    minimum_distance = float("inf")

    for index, stroke in enumerate(strokes):

        points = stroke["points"]

        if len(points) == 0:
            continue

        if len(points) == 1:

            d = distance(position, points[0])

            if d < minimum_distance:
                minimum_distance = d
                nearest_index = index

        else:

            for i in range(len(points) - 1):

                d = point_to_segment_distance(position, points[i], points[i + 1])

                if d < minimum_distance:
                    minimum_distance = d
                    nearest_index = index

    if minimum_distance <= SELECT_DISTANCE:
        return nearest_index

    return None


# -------------------------------
# Check panel boundaries
# -------------------------------


def is_inside_panel(position):

    x, y = position

    return (
        PANEL_X <= x <= PANEL_X + PANEL_WIDTH and PANEL_Y <= y <= PANEL_Y + PANEL_HEIGHT
    )


# -------------------------------
# Get selected tool
# -------------------------------


def get_tool_at_position(position):

    for color_name, center in COLOR_BUTTONS.items():

        if distance(position, center) <= BUTTON_RADIUS + 8:
            return color_name

    if distance(position, PLUS_BUTTON) <= BUTTON_RADIUS + 8:
        return "PLUS"

    if distance(position, MINUS_BUTTON) <= BUTTON_RADIUS + 8:
        return "MINUS"

    return None


# -------------------------------
# Handle tool selection
# -------------------------------


def update_tool_selection(position):

    global current_color
    global current_thickness
    global hover_target
    global hover_frames
    global activated_target

    target = get_tool_at_position(position)

    if target is None:

        hover_target = None
        hover_frames = 0
        activated_target = None

        return

    if target != hover_target:

        hover_target = target
        hover_frames = 1
        activated_target = None

    else:

        hover_frames += 1

    # Wait before selecting a tool
    if hover_frames >= TOOL_HOLD_FRAMES:

        if activated_target != target:

            if target in COLORS:
                current_color = COLORS[target]

            elif target == "PLUS":
                current_thickness = min(current_thickness + 1, MAX_THICKNESS)

            elif target == "MINUS":
                current_thickness = max(current_thickness - 1, MIN_THICKNESS)

            activated_target = target


# -------------------------------
# Draw hand skeleton
# -------------------------------


def draw_skeleton(image, landmarks, color):

    for connection in mp_hands.HAND_CONNECTIONS:

        start_index = connection[0]
        end_index = connection[1]

        start_point = get_screen_position(landmarks[start_index])

        end_point = get_screen_position(landmarks[end_index])

        cv2.line(image, start_point, end_point, color, SKELETON_THICKNESS)

    # Draw hand landmarks
    for landmark in landmarks:

        point = get_screen_position(landmark)

        cv2.circle(image, point, 5, LIGHT_BLUE, -1)


# -------------------------------
# Draw saved strokes
# -------------------------------


def draw_all_strokes(image):

    for index, stroke in enumerate(strokes):

        points = stroke["points"]

        if len(points) < 2:
            continue

        color = stroke["color"]
        thickness = stroke["thickness"]

        if index == selected_stroke_index:
            color = GREEN

        for i in range(len(points) - 1):

            cv2.line(image, points[i], points[i + 1], color, thickness, cv2.LINE_AA)


# -------------------------------
# Draw tool panel
# -------------------------------


def draw_tool_panel(image):

    # Draw panel background
    cv2.rectangle(
        image,
        (PANEL_X, PANEL_Y),
        (PANEL_X + PANEL_WIDTH, PANEL_Y + PANEL_HEIGHT),
        (35, 35, 35),
        -1,
    )

    cv2.rectangle(
        image,
        (PANEL_X, PANEL_Y),
        (PANEL_X + PANEL_WIDTH, PANEL_Y + PANEL_HEIGHT),
        WHITE,
        2,
    )

    cv2.putText(
        image, "DRAWING TOOLS", (35, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.55, WHITE, 1
    )

    # Draw color buttons
    for color_name, center in COLOR_BUTTONS.items():

        color = COLORS[color_name]

        cv2.circle(image, center, BUTTON_RADIUS, color, -1)

        if np.array_equal(color, current_color):

            cv2.circle(image, center, BUTTON_RADIUS + 4, WHITE, 2)

    # Draw thickness buttons
    for center, symbol in [(PLUS_BUTTON, "+"), (MINUS_BUTTON, "-")]:

        cv2.circle(image, center, BUTTON_RADIUS, (70, 70, 70), -1)

        cv2.circle(image, center, BUTTON_RADIUS, WHITE, 1)

        cv2.putText(
            image,
            symbol,
            (center[0] - 9, center[1] + 9),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            WHITE,
            2,
        )

    # Show current thickness
    cv2.putText(
        image,
        f"Size: {current_thickness}",
        (35, 145),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        WHITE,
        1,
    )

    # Show selection progress
    if hover_target is not None:

        progress = min(hover_frames / TOOL_HOLD_FRAMES, 1.0)

        cv2.putText(
            image,
            f"Select: {int(progress * 100)}%",
            (175, 145),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            GREEN,
            1,
        )


# -------------------------------
# Draw left hand cursor
# -------------------------------


def draw_left_cursor(image):

    if left_cursor_position is None:
        return

    # Draw cursor above the panel
    cv2.circle(image, left_cursor_position, 13, WHITE, 3)

    cv2.circle(image, left_cursor_position, 6, GREEN, -1)


# -------------------------------
# Main loop
# -------------------------------

while cap.isOpened():

    success, frame = cap.read()

    if not success:
        print("Camera error!")
        break

    # Flip camera image
    frame = cv2.flip(frame, 1)

    # Convert image to RGB
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    results = hands.process(rgb_frame)

    # Create black canvas
    canvas = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)

    # Reset cursor position every frame
    left_cursor_position = None

    # Store detected hands
    detected_hands = {}

    if results.multi_hand_landmarks:

        for hand_landmarks, handedness in zip(
            results.multi_hand_landmarks, results.multi_handedness
        ):

            label = handedness.classification[0].label

            raw_landmarks = [[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]

            landmarks = smooth_landmarks(label, raw_landmarks)

            detected_hands[label] = landmarks

    # ---------------------------
    # Draw hand skeletons
    # ---------------------------

    for label, landmarks in detected_hands.items():

        skeleton_color = BLUE if label == "Right" else GREEN

        draw_skeleton(canvas, landmarks, skeleton_color)

    # ---------------------------
    # Left hand: Tool control
    # ---------------------------

    if "Left" in detected_hands:

        left_hand = detected_hands["Left"]

        left_index_up = left_hand[8][1] < left_hand[6][1]

        left_middle_down = left_hand[12][1] > left_hand[10][1]

        # Use the index finger to select tools
        if left_index_up and left_middle_down:

            left_cursor_position = get_screen_position(left_hand[8])

            update_tool_selection(left_cursor_position)

        else:

            hover_target = None
            hover_frames = 0
            activated_target = None

    else:

        hover_target = None
        hover_frames = 0
        activated_target = None

    # ---------------------------
    # Right hand: Drawing control
    # ---------------------------

    if "Right" in detected_hands:

        right_hand = detected_hands["Right"]

        # Check finger positions
        index_up = right_hand[8][1] < right_hand[6][1]

        middle_up = right_hand[12][1] < right_hand[10][1]

        # Get thumb and index positions
        thumb_tip = right_hand[4]
        index_tip = right_hand[8]

        # Calculate pinch distance
        pinch_distance = math.hypot(
            thumb_tip[0] - index_tip[0], thumb_tip[1] - index_tip[1]
        )

        # Detect pinch gesture
        if not pinching:

            if pinch_distance < PINCH_START:

                pinching = True

                pinch_position = (
                    (thumb_tip[0] + index_tip[0]) / 2,
                    (thumb_tip[1] + index_tip[1]) / 2,
                )

                pinch_position = get_screen_position(pinch_position)

                # Select the closest stroke
                selected_stroke_index = find_nearest_stroke(pinch_position)

                previous_position = pinch_position

                current_stroke = None

        elif pinch_distance > PINCH_END:

            pinching = False
            selected_stroke_index = None
            previous_position = None

        # Move selected stroke
        if pinching:

            current_stroke = None

            pinch_position = (
                (thumb_tip[0] + index_tip[0]) / 2,
                (thumb_tip[1] + index_tip[1]) / 2,
            )

            pinch_position = get_screen_position(pinch_position)

            if selected_stroke_index is not None and previous_position is not None:

                dx = int((pinch_position[0] - previous_position[0]) * MOVE_GAIN)

                dy = int((pinch_position[1] - previous_position[1]) * MOVE_GAIN)

                # Move only the selected stroke
                points = strokes[selected_stroke_index]["points"]

                for i in range(len(points)):

                    x, y = points[i]

                    points[i] = (x + dx, y + dy)

            previous_position = pinch_position

        # Draw with index and middle fingers
        elif index_up and middle_up:

            drawing = True

            draw_position = get_screen_position(right_hand[8])

            # Avoid drawing over the tool panel
            if not is_inside_panel(draw_position):

                if current_stroke is None:

                    # Start a new stroke
                    current_stroke = {
                        "points": [draw_position],
                        "color": current_color,
                        "thickness": current_thickness,
                    }

                    strokes.append(current_stroke)

                else:

                    last_position = current_stroke["points"][-1]

                    # Avoid adding too many points
                    if distance(draw_position, last_position) > 3:

                        current_stroke["points"].append(draw_position)

        else:

            drawing = False
            current_stroke = None

    else:

        # Reset drawing state when right hand is lost
        drawing = False
        pinching = False

        current_stroke = None
        selected_stroke_index = None
        previous_position = None

    # ---------------------------
    # Draw all strokes
    # ---------------------------

    draw_all_strokes(canvas)

    # ---------------------------
    # Draw tool panel
    # ---------------------------

    draw_tool_panel(canvas)

    # Draw cursor after the panel
    draw_left_cursor(canvas)

    # ---------------------------
    # Show current mode
    # ---------------------------

    if pinching:

        status = "MOVE MODE"
        status_color = GREEN

    elif drawing:

        status = "DRAWING MODE"
        status_color = LIGHT_BLUE

    else:

        status = "WAITING..."
        status_color = WHITE

    cv2.putText(
        canvas,
        status,
        (WIDTH - 280, 45),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        status_color,
        2,
    )

    cv2.putText(
        canvas,
        "Q: Quit | C: Clear",
        (30, HEIGHT - 25),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        WHITE,
        2,
    )

    # Show output
    cv2.imshow("Air Drawing - Two Hand Control", canvas)

    # Keyboard controls
    key = cv2.waitKey(1) & 0xFF

    if key == ord("q"):
        break

    elif key == ord("c"):

        strokes.clear()
        current_stroke = None
        selected_stroke_index = None


# -------------------------------
# Release resources
# -------------------------------

cap.release()
hands.close()
cv2.destroyAllWindows()
