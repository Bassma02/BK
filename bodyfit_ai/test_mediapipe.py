import cv2
import mediapipe as mp

mp_pose = mp.solutions.pose
pose = mp_pose.Pose(static_image_mode=True)

image = cv2.imread("person2.jpg")  # mets une image dans le même dossier
image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

results = pose.process(image_rgb)

if not results.pose_landmarks:
    print("❌ Aucune personne détectée")
else:
    print("✔ Landmarks détectés !")
    print(results.pose_landmarks)
