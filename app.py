from flask import Flask, Response, render_template_string
import cv2

app = Flask(__name__)

cap = cv2.VideoCapture(0) # 0 = default camera
#cap.set(3, 640)
#cap.set(4, 480)

def generate_frames():
    while True:
        ret, img = cap.read()
        if not ret:
            break

        ret, buffer = cv2.imencode(".jpg", img)
        if not ret:
            continue

        frame = buffer.tobytes()

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        )

def startCamStream() :
    while True:
        ret, img= cap.read()
        cv2.imshow('Webcam', img)

        if cv2.waitKey(1) == ord('q'):
            break

def endCamStream():
    cap.release()
    cv2.destroyAllWindows()

# Feat: Saved Clips:
from datetime import datetime as dt
import os
from pathlib import Path

def save_video():
    new_trainclip = "trainclip-" + dt.today().strftime("%Y%m%d_%H%M%S")
    print(new_trainclip)


# We need to build a list that is sorted by the datetime of video creation
# We actually need 2 app.route'
# One for 

# -----------------------------------------------------------------------------
@app.route("/")
def home():
    return """
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Autumn\'s Train Spotter</title>
        </head>
        <body>
            <h1>Webcam Feed</h1>
            <img src="{{ url_for('video_feed') }}" width="640" height="480">
        </body>
        </html>
    """

@app.route("/video_feed")
    def video_feed():
        return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame')


if __name__ == "__main__":
    app.run(debug=True)
