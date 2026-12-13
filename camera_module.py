# camera_module.py
import cv2
from PIL import Image
import io
import mysql.connector

def save_captured_image(user_id, frame):
    # Convert OpenCV BGR to PNG bytes
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img_pil = Image.fromarray(frame_rgb)
    
    buf = io.BytesIO()
    img_pil.save(buf, format="PNG")
    img_bytes = buf.getvalue()
    
    # Save to MySQL database
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="root123",
        database="clinic_db"
    )
    cursor = conn.cursor()
    
    sql = "UPDATE users SET profile_image=%s WHERE id=%s"
    cursor.execute(sql, (img_bytes, user_id))
    conn.commit()
    cursor.close()
    conn.close()
    
    print("Profile image saved successfully!")

def open_camera(user_id):
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Cannot access camera")
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        cv2.imshow("Capture Photo - Press 'c' to capture", frame)

        key = cv2.waitKey(1)
        if key & 0xFF == ord('c'):
            save_captured_image(user_id, frame)
            break
        elif key & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()