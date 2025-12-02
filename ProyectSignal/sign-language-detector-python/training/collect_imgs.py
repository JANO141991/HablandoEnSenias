import os
import cv2
import mediapipe as mp
import sys
from pathlib import Path

# Importar configuración del proyecto
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
try:
    from config import DATA_STORAGE_DIR
    DATA_DIR = DATA_STORAGE_DIR / "raw_images"
except ImportError:
    DATA_DIR = Path('./data')

if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# Definir las etiquetas de las clases
CLASS_LABELS = [
    'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 
    'N', 'ENIE', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z'
]

DATASET_SIZE = 300

def get_display_label(label):
    return 'Ñ' if label == 'ENIE' else label

def collect_for_label(label, cap, hands, mp_drawing, mp_drawing_styles, mp_hands):
    class_dir = os.path.join(DATA_DIR, label)
    if not os.path.exists(class_dir):
        os.makedirs(class_dir)

    display_label = get_display_label(label)
    print(f'Preparando recolección para: {display_label}')

    # Fase de preparación
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Error de cámara")
            return False

        # Procesamiento visual
        frame = cv2.flip(frame, 1) # Espejo
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(img_rgb)
        
        preview_frame = frame.copy()
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    preview_frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing_styles.get_default_hand_landmarks_style(),
                    mp_drawing_styles.get_default_hand_connections_style())

        # UI Text
        cv2.putText(preview_frame, f'Recolectando: {display_label}', (50, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
        cv2.putText(preview_frame, 'Presiona "Q" para iniciar', (50, 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(preview_frame, 'Presiona "ESC" para cancelar', (50, 140), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        cv2.imshow('Recoleccion de Datos', preview_frame)
        key = cv2.waitKey(25)
        if key == ord('q') or key == ord('Q'):
            break
        elif key == 27: # ESC
            return False

    # Fase de captura
    counter = 0
    while counter < DATASET_SIZE:
        ret, frame = cap.read()
        if not ret:
            break
            
        frame = cv2.flip(frame, 1)
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(img_rgb)
        
        # Solo guardar si se detecta mano
        if results.multi_hand_landmarks:
            save_path = os.path.join(class_dir, f'{counter}.jpg')
            cv2.imwrite(save_path, frame)
            counter += 1
            
            # Feedback visual
            cv2.putText(frame, f'Capturando: {counter}/{DATASET_SIZE}', (50, 50), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
        else:
            cv2.putText(frame, 'Mano no detectada', (50, 50), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)

        cv2.imshow('Recoleccion de Datos', frame)
        if cv2.waitKey(1) == 27: # ESC
            return False
            
    print(f"Completado: {display_label}")
    return True

def main():
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    mp_drawing_styles = mp.solutions.drawing_styles
    hands = mp_hands.Hands(static_image_mode=False, max_num_hands=1, min_detection_confidence=0.5)

    cap = cv2.VideoCapture(0) # Intentar cámara default
    if not cap.isOpened():
        cap = cv2.VideoCapture(1) # Intentar segunda cámara
        if not cap.isOpened():
            print("No se encontró cámara.")
            return

    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print("=== RECOLECCIÓN DE DATOS ===")
        print(f"Guardando en: {DATA_DIR}")
        print("1. Recolectar TODAS las letras (A-Z + Ñ)")
        print("2. Recolectar una letra específica")
        print("3. Salir")
        
        opcion = input("\nSelecciona una opción: ")
        
        if opcion == '1':
            for label in CLASS_LABELS:
                if not collect_for_label(label, cap, hands, mp_drawing, mp_drawing_styles, mp_hands):
                    print("Recolección cancelada.")
                    break
        elif opcion == '2':
            letra = input("Ingresa la letra a recolectar (ej. A, B, Ñ): ").upper()
            if letra == 'Ñ':
                target = 'ENIE'
            elif letra in CLASS_LABELS:
                target = letra
            else:
                print("Letra no válida.")
                input("Enter para continuar...")
                continue
                
            collect_for_label(target, cap, hands, mp_drawing, mp_drawing_styles, mp_hands)
            
        elif opcion == '3':
            break
            
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
