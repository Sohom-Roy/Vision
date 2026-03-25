import cv2

for i in range(6):
    cap = cv2.VideoCapture(i)
    
    if cap.isOpened():
        ret, frame = cap.read()
        
        if ret:
            print(f"✅ Camera working at index {i}")
            cv2.imshow(f"Camera Index {i}", frame)
            cv2.waitKey(2000)  # shows for 2 seconds
        
        cap.release()
    else:
        print(f"❌ No camera at index {i}")

cv2.destroyAllWindows()