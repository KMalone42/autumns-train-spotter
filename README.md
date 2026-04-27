# Pythonic Camera Streaming
🍂

> Using YOLO (You Only Look Once) to detect trains

Web interface: Flask

Feat: Clipping Trains:
>The application should detect trains (Using YOLO) and clip out 5 seconds 
>before the train appears and frame and 5 seconds after the train disappears 
>from frame.

Layout:
Tabs
1. Live
2. Saved Clips (Sorted by Date.)
3. Backup.

## Startup: 
mkdir autumns-train-spotter
cd autumns-train-spotter
python3 -m venv venv
source venv/bin/activate
pip install flask
pip install opencv-python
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
