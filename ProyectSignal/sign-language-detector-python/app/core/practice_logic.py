import cv2
from .detector import SignLanguageDetector

def try_open_camera():
    # Intentar índices comunes
    for idx in [0]:
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            print(f"Cámara conectada en índice {idx}")
            return cap
    return None

def run_free_practice():
    print("[Práctica Libre] Iniciando...")
    
    # Inicializar detector
    try:
        detector = SignLanguageDetector(max_num_hands=1, min_detection_confidence=0.3)
    except FileNotFoundError as e:
        print(f"Error fatal: {e}")
        return

    cap = try_open_camera()
    if not cap:
        print("Error: No se pudo abrir ninguna cámara.")
        return

    print("Iniciando Práctica Libre. Presiona 'Q' para salir.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Procesar con el detector
        # El detector ya dibuja landmarks y predicción actual
        pred_label, confidence, frame = detector.process_frame(frame)
        
        # Overlay simple
        cv2.putText(frame, "Modo: Practica Libre (Q para salir)", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        cv2.imshow('Practica Libre', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

def run_letter_practice(target_letter):
    import time
    print(f"[Práctica por Letra] Iniciando para letra: {target_letter}")
    
    try:
        detector = SignLanguageDetector(max_num_hands=1, min_detection_confidence=0.3)
    except FileNotFoundError as e:
        print(f"Error fatal: {e}")
        return None

    cap = try_open_camera()
    if not cap:
        print("Error: No se pudo abrir ninguna cámara.")
        return None

    print(f"Practicando letra {target_letter}. Presiona 'Q' para salir.")
    
    start_time = time.time()
    success = False

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        pred_label, confidence, frame = detector.process_frame(frame)
        
        # Feedback visual
        color = (255, 255, 255) # Blanco por defecto
        mensaje = f"Practica la letra: {target_letter}"
        
        if pred_label == target_letter:
            color = (0, 255, 0) # Verde si es correcto
            mensaje = f"¡CORRECTO! Es la {target_letter}"
            success = True # Marcamos éxito si al menos una vez lo logra
        
        cv2.putText(frame, mensaje, (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        
        cv2.putText(frame, "Presiona 'Q' para salir", (10, 70), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 1)
        
        cv2.imshow(f'Practica Letra {target_letter}', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    
    elapsed_time = time.time() - start_time
    return elapsed_time, target_letter, success
