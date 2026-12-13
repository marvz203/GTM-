def capture_from_camera(patient_id, avatar_label, get_connection_func, make_circle_func):
    import cv2
    from PIL import Image
    import io
    from customtkinter import CTkImage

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
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            img_circle = make_circle_func(img)  # use passed function

            # Save to DB
            img_bytes = io.BytesIO()
            img_circle.save(img_bytes, format="PNG")
            binary_data = img_bytes.getvalue()

            conn = get_connection_func()
            cursor = conn.cursor()
            cursor.execute("UPDATE patients SET profile_image=%s WHERE id=%s", (binary_data, patient_id))
            conn.commit()
            cursor.close()
            conn.close()

            photo = CTkImage(light_image=img_circle, dark_image=img_circle, size=(130, 130))
            avatar_label.configure(image=photo)
            avatar_label.image = photo
            break
        elif key & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()