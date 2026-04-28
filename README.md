# Pythonic Camera Streaming
🍂

> Using YOLO (You Only Look Once) to detect trains

Web interface: Flask

Feat: Clipping Trains:
>The application should detect trains (Using YOLO) and clip out 5 seconds 
>before the train appears and frame and 5 seconds after the train disappears 
>from frame.

Feat: UX:
>Tabs Layout:
    >1. Live
    >2. Saved Clips 

Feat: Saved Clips:
>1. Sort by Date
>2. Delete Saved Clips
>3. Low storage Detection
https://docs.opencv.org/4.x/d8/dfe/classcv_1_1VideoCapture.html
https://docs.opencv.org/4.x/dd/d9e/classcv_1_1VideoWriter.html
On Linux FFMPEG is used to write videos;
On Windows FFMPEG or MSWF or DSHOW is used;
On MacOSX AVFoundation is used.

Feat: YOLO Box Viewer:
>Toggle: Clips shouldn't always include the yolo boxes

Feat: Paralax Scrolling:
>This website should be beautiful just like her :3
>Paralax scrolling is a way to make beautiful websites.

Feat: Video player:
>The stream should not be a fixed size, users should still be greeted by a 
>small stream viewer but have the choice to either go into theatre mode or fullscreen

Feat: Docker Deploy:
>This project should be able to be launched in a docker container.

Feat: trainer:
>There should be a third tab for training the YOLO model, if it is getting 
>something wrong we need to be able to feed it video and train it on data, in 
>this case we will need to label train video for the model most likely.

Feat: Multi-cam:
>There should be an expandable list beneath the live feed that allows a user 
>to swap between other existing web cams.

## Startup: 
mkdir autumns-train-spotter
cd autumns-train-spotter
python3 -m venv venv
source venv/bin/activate
pip install flask
pip install opencv-python
pip install ultralytics
touch app.py

### write a minimal app to app.py
```python
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "Flask app running"

if __name__ == "__main__":
    app.run(debug=True)
```

export FLASK_APP=app.py
flask run
http://127.0.0.1:5000
pip freeze > requirements.txt

## Git setup
git init
touch .gitignore
goto: https://github.com/github/gitignore/blob/main/Python.gitignore
ctrl-c, ctrl-v
git add .gitignore README.md app.py requirements.txt
git commit -m "initial commit"

## About Flask
https://python-adv-web-apps.readthedocs.io/en/latest/flask3.html?utm_source=chatgpt.com
```
my-flask-app
   ├── static/
   │   └── css/
   │       └── main.css
   ├── templates/
   │   ├── index.html
   │   └── student.html
   ├── data.py
   └── students.py
```

Dealing with stream vs video
videos can live in static/
@app.route will handle the stream. so we need to figure out how to do opencv-python -> @app.route




## Nix instructions
```bash
cd ~/Development/autumns-train-spotter
nix-shell
rm -rf venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 app.py
```
