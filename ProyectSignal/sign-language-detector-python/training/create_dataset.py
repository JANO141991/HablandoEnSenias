import os
import pickle
import mediapipe as mp
import cv2
import sys
from pathlib import Path

# Importar configuración del proyecto
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
try:
    from config import DATA_STORAGE_DIR
    DATA_DIR = DATA_STORAGE_DIR / "raw_images"
    OUTPUT_FILE = DATA_STORAGE_DIR / "data.pickle"
except ImportError:
    DATA_DIR = Path('./data')
    OUTPUT_FILE = Path('data.pickle')

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

hands = mp_hands.Hands(static_image_mode=True, min_detection_confidence=0.3)

data = []
labels = []

if not os.path.exists(DATA_DIR):
    print(f"Error: No se encontró el directorio de datos: {DATA_DIR}")
    exit()

print(f"Procesando imágenes desde: {DATA_DIR}")

for dir_ in os.listdir(DATA_DIR):
    dir_path = os.path.join(DATA_DIR, dir_)
    # Ignorar archivos, solo procesar directorios
    if not os.path.isdir(dir_path):
        continue
    for img_path in os.listdir(dir_path):
        data_aux = []

        x_ = []
        y_ = []

        img = cv2.imread(os.path.join(dir_path, img_path))
        if img is None:
            print(f"Error al leer la imagen: {os.path.join(DATA_DIR, dir_, img_path)}")
            continue
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
import os
import pickle
import mediapipe as mp
import cv2
import sys
from pathlib import Path

# Importar configuración del proyecto
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
try:
    from config import DATA_STORAGE_DIR
    DATA_DIR = DATA_STORAGE_DIR / "raw_images"
    OUTPUT_FILE = DATA_STORAGE_DIR / "data.pickle"
except ImportError:
    DATA_DIR = Path('./data')
    OUTPUT_FILE = Path('data.pickle')

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

hands = mp_hands.Hands(static_image_mode=True, min_detection_confidence=0.3)

data = []
labels = []

if not os.path.exists(DATA_DIR):
    print(f"Error: No se encontró el directorio de datos: {DATA_DIR}")
    exit()

print(f"Procesando imágenes desde: {DATA_DIR}")

for dir_ in os.listdir(DATA_DIR):
    dir_path = os.path.join(DATA_DIR, dir_)
    # Ignorar archivos, solo procesar directorios
    if not os.path.isdir(dir_path):
        continue
    for img_path in os.listdir(dir_path):
        data_aux = []

        # x_ = [] # Moved inside the if block
        # y_ = [] # Moved inside the if block

        img = cv2.imread(os.path.join(dir_path, img_path))
        if img is None:
            print(f"Error al leer la imagen: {os.path.join(DATA_DIR, dir_, img_path)}")
            continue
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        results = hands.process(img_rgb)
        if results.multi_hand_landmarks:
            # Solo procesar la primera mano detectada para mantener consistencia
            hand_landmarks = results.multi_hand_landmarks[0]
            
            # 1. Procesar mano ORIGINAL
            x_ = []
            y_ = []
            for i in range(len(hand_landmarks.landmark)):
                x = hand_landmarks.landmark[i].x
                y = hand_landmarks.landmark[i].y
                x_.append(x)
                y_.append(y)

            data_aux = []
            for i in range(len(hand_landmarks.landmark)):
                x = hand_landmarks.landmark[i].x
                y = hand_landmarks.landmark[i].y
                data_aux.append(x - min(x_))
                data_aux.append(y - min(y_))

            if len(data_aux) == 42:
                data.append(data_aux)
                labels.append(dir_)

            # 2. Procesar mano ESPEJO (Data Augmentation)
            # Simula la mano opuesta invirtiendo el eje X
            x_mirror = []
            for i in range(len(hand_landmarks.landmark)):
                # Invertir coordenada X (asumiendo rango 0-1)
                x_mirror.append(1.0 - hand_landmarks.landmark[i].x)
            
            data_aux_mirror = []
            for i in range(len(hand_landmarks.landmark)):
                # Normalizar usando el nuevo X invertido
                x_new = x_mirror[i]
                y_new = hand_landmarks.landmark[i].y # Y no cambia
                
                data_aux_mirror.append(x_new - min(x_mirror))
                data_aux_mirror.append(y_new - min(y_))
            
            if len(data_aux_mirror) == 42:
                data.append(data_aux_mirror)
                labels.append(dir_)

print(f"Guardando dataset en: {OUTPUT_FILE}")
f = open(OUTPUT_FILE, 'wb')
pickle.dump({'data': data, 'labels': labels}, f)
f.close()
print("Dataset creado exitosamente.")
