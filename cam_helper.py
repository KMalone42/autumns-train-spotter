import cv2

cap = cv2.VideoCapture(0) # 0 = default camera
#cap.set(3, 640)
#cap.set(4, 480)

def startCamStream() :
    while True:
        ret, img= cap.read()
        cv2.imshow('Webcam', img)

        if cv2.waitKey(1) == ord('q'):
            break

def endCamStream():
    cap.release()
    cv2.destroyAllWindows()
