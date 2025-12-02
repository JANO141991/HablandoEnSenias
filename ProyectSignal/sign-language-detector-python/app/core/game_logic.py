import cv2
import time
import numpy as np
from .detector import SignLanguageDetector

# Configuración del juego
CLASS_LABELS = [
    'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'K', 'L',
    'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y'
]

DISPLAY_MAP = {
    'ENIE': 'Ñ'
}

# Parámetros de juego
STREAK_NEEDED = 5       # Frames consecutivos manteniendo la letra
THRESHOLD = 0.85        # Confianza mínima

def format_elapsed(seconds):
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"

def try_open_camera():
    # Intentar índices comunes
    for idx in [0]:
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            print(f"Cámara conectada en índice {idx}")
            return cap
    return None

def run_game():
    print("[Juego] Iniciando...")
    
    # Inicializar detector
    try:
        detector = SignLanguageDetector(max_num_hands=2, min_detection_confidence=0.5)
    except FileNotFoundError as e:
        print(f"Error fatal: {e}")
        return None, None, None

    cap = try_open_camera()
    if not cap:
        print("Error: No se pudo abrir ninguna cámara.")
        return None, None, None

    # Estado del juego
    current_index = 0
    streak_frames = 0
    start_time = time.time()
    finished_time = None
    final_elapsed = None
    
    # Métricas
    letter_start_time = time.time()
    current_letter_attempts = 0
    current_letter_confidences = []
    session_details = [] # Lista de dicts con métricas por letra
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Error al leer frame.")
            break
            
        H, W, _ = frame.shape
        
        # Procesar con el detector
        pred_label, confidence, frame = detector.process_frame(frame)
        
        # Lógica del juego
        if finished_time is not None:
            # Juego terminado
            elapsed = finished_time - start_time
            cv2.putText(frame, "¡FELICIDADES!", (W//2 - 150, H//2 - 50), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)
            cv2.putText(frame, f"Tiempo: {format_elapsed(elapsed)}", (W//2 - 120, H//2 + 20), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
            cv2.putText(frame, "Presiona Q para salir", (W//2 - 130, H//2 + 70), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
            final_elapsed = elapsed
        else:
            # Juego en curso
            target_label = CLASS_LABELS[current_index]
            target_display = DISPLAY_MAP.get(target_label, target_label)
            
            # Actualizar métricas de la letra actual
            current_letter_attempts += 1
            if pred_label == target_label:
                current_letter_confidences.append(confidence)
            
            # Verificar si la predicción coincide con el objetivo
            if pred_label == target_label and confidence >= THRESHOLD:
                streak_frames += 1
            else:
                streak_frames = 0
            
            # Avanzar si se cumple la racha
            if streak_frames >= STREAK_NEEDED:
                # Registrar métricas de la letra completada
                letter_end_time = time.time()
                avg_conf = np.mean(current_letter_confidences) if current_letter_confidences else 0.0
                
                session_details.append({
                    'letra': target_label,
                    'tiempo_ms': int((letter_end_time - letter_start_time) * 1000),
                    'intentos': current_letter_attempts,
                    'confianza': float(avg_conf)
                })
                
                # Resetear métricas para la siguiente letra
                current_index += 1
                streak_frames = 0
                letter_start_time = time.time()
                current_letter_attempts = 0
                current_letter_confidences = []

                if current_index >= len(CLASS_LABELS):
                    finished_time = time.time()
            
            # HUD
            elapsed = time.time() - start_time
            progress_txt = f"Progreso: {current_index}/{len(CLASS_LABELS)}"
            hud = f"Objetivo: {target_display}  |  {progress_txt}  |  Tiempo: {format_elapsed(elapsed)}"
            
            # Fondo semitransparente para el HUD
            cv2.rectangle(frame, (0, 0), (W, 60), (0, 0, 0), -1)
            cv2.putText(frame, hud, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Barra de progreso de racha (opcional)
            if streak_frames > 0:
                bar_width = int((streak_frames / STREAK_NEEDED) * W)
                cv2.rectangle(frame, (0, 55), (bar_width, 60), (0, 255, 0), -1)

        cv2.imshow('Dactilología A->Z', frame)
        
        k = cv2.waitKey(1) & 0xFF
        if k in (ord('q'), ord('Q')):
            if finished_time is None:
                final_elapsed = time.time() - start_time
                # Registrar métrica parcial de la letra actual (opcional, o descartar)
            break
        if k in (ord('r'), ord('R')):
            current_index = 0
            streak_frames = 0
            start_time = time.time()
            finished_time = None
            final_elapsed = None
            # Reset métricas
            letter_start_time = time.time()
            current_letter_attempts = 0
            current_letter_confidences = []
            session_details = []

    cap.release()
    cv2.destroyAllWindows()
    
    last_letter = CLASS_LABELS[current_index] if current_index < len(CLASS_LABELS) else "Completo"
    return final_elapsed, last_letter, session_details

