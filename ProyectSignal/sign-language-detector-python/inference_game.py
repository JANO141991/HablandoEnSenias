import os
import time
from pathlib import Path
import pickle
import cv2
import mediapipe as mp
import numpy as np

"""
Juego de dactilología A→Z (incluye ENIE) con umbral ≥85% por letra.
- Módulo APARTE que intenta reutilizar tu inference classifier si existe.
- Avanza solo si la predicción actual (prob más alta) >= 0.85 para la letra objetivo.
- Cronometra el tiempo total desde que inicia la secuencia (A) hasta completar Z.
- Teclas: Q/q salir, R/r reiniciar.

Integración con tu inference classifier:
1) Intentará importar funciones desde `inference_classifier` (mismo proyecto):
   - `get_model_bundle()` → retorna (model, scaler, labels_dict)
   - `predict_proba_from_features(model, scaler, features)` → np.array shape (n_classes,)
2) Si no existe, usa un *fallback* interno que carga `model.p` y hace `predict_proba`.

Consistencia esperada del modelo:
- 1 mano (42 features: 21 landmarks × (x,y) absolutos) + StandardScaler.
"""

# =====================
# Configuración general
# =====================
THRESHOLD = 0.85          # 85%
MAX_NUM_HANDS = 1         # 1 mano para 42 valores
EXPECTED_LANDMARKS = 42   # 21 landmarks * (x,y)
CAMERA_CANDIDATES = [1, 0, 2]  # Intenta primero la cámara 1

# Orden específico de clases usado en tu dataset (incluye ENIE)
CLASS_LABELS = [
    'A','B','C','D','E','F','G','H','I','J','K','L','M','N','ENIE','O','P','Q','R','S','T','U','V','W','X','Y','Z'
]

# Mapa para mostrar "Ñ" en pantalla, manteniendo la etiqueta de clase "ENIE"
DISPLAY_MAP = {lbl: ('Ñ' if lbl == 'ENIE' else lbl) for lbl in CLASS_LABELS}

# =====================
# Capa de integración con tu inference classifier
# =====================

def _fallback_load_model_bundle():
    """Carga (model, scaler, labels_dict) desde model.p cuando no hay módulo externo."""
    # Busca model.p dos niveles arriba por compatibilidad con tu estructura previa
    MODEL_PATH = (Path(__file__).resolve().parents[2] / 'model.p')
    if not MODEL_PATH.exists():
        # Alternativas comunes
        alt1 = Path(__file__).resolve().parent / 'model.p'
        alt2 = Path(__file__).resolve().parent / 'models' / 'model.p'
        for alt in (alt1, alt2):
            if alt.exists():
                MODEL_PATH = alt
                break
    with open(MODEL_PATH, 'rb') as f:
        model_dict = pickle.load(f)
    model = model_dict['model']
    scaler = model_dict['scaler']
    label_map = model_dict['label_map']  # str -> int
    labels_dict = {v: k for k, v in label_map.items()}  # int -> str
    return model, scaler, labels_dict


def _fallback_predict_proba(model, scaler, features: np.ndarray) -> np.ndarray:
    X = features.reshape(1, -1)
    Xn = scaler.transform(X)
    return model.predict_proba(Xn)[0]


try:
    # Si el usuario tiene un módulo de inferencia propio, lo usamos.
    from inference_classifier import get_model_bundle, predict_proba_from_features
    MODEL, SCALER, LABELS_DICT = get_model_bundle()
    def predict_proba_adapter(features: np.ndarray) -> np.ndarray:
        return predict_proba_from_features(MODEL, SCALER, features)
    print("[Juego] Usando inference_classifier externo.")
except Exception as e:
    print(f"[Juego] No se pudo usar inference_classifier externo: {e}. Usando fallback.")
    MODEL, SCALER, LABELS_DICT = _fallback_load_model_bundle()
    def predict_proba_adapter(features: np.ndarray) -> np.ndarray:
        return _fallback_predict_proba(MODEL, SCALER, features)

# =====================
# Inicializar MediaPipe
# =====================
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

hands = mp_hands.Hands(
    static_image_mode=False,           # mejor para video
    max_num_hands=MAX_NUM_HANDS,
    min_detection_confidence=0.3,
    min_tracking_confidence=0.3,
)

# =====================
# Utilidades
# =====================

def try_open_camera():
    # Forzar cámara 1 (DroidCam)
    idx = 0
    cap = cv2.VideoCapture(idx)
    if cap.isOpened():
        print(f"Cámara conectada en índice {idx}")
        return cap
    
    # Si falla, intenta otras
    print(f"No se pudo abrir cámara {idx}, probando alternativas...")
    for idx in CAMERA_CANDIDATES:
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            print(f"Cámara conectada en índice {idx}")
            return cap
    print("No se encontró ninguna cámara disponible")
    return None


def format_elapsed(seconds: float) -> str:
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"


# =====================
# Lógica del juego
# =====================

def run_game():
    cap = try_open_camera()
    if cap is None:
        return

    current_index = 0                  # índice en CLASS_LABELS
    streak_frames = 0                  # estabilidad de detección (anti-flicker)
    STREAK_NEEDED = 5                  # frames consecutivos >= THRESHOLD para validar letra

    start_time = time.time()           # crono desde que inicia la secuencia (A)
    finished_time = None

    while cap.isOpened():
        ok, frame = cap.read()
        if not ok:
            print("Error al capturar la imagen de la cámara.")
            break

        H, W, _ = frame.shape

        # Si ya terminamos, solo mostrar resultado final hasta salir o reiniciar
        if finished_time is not None:
            elapsed_total = finished_time - start_time
            overlay = f"COMPLETADO  A→Z  Tiempo total: {format_elapsed(elapsed_total)}"
            cv2.putText(frame, overlay, (30, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2, cv2.LINE_AA)
            cv2.putText(frame, "Presiona R para reiniciar o Q para salir", (30, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            cv2.imshow('Dactilología A→Z', frame)

            k = cv2.waitKey(1) & 0xFF
            if k in (ord('q'), ord('Q')):
                break
            if k in (ord('r'), ord('R')):
                # Reiniciar estado
                current_index = 0
                streak_frames = 0
                start_time = time.time()
                finished_time = None
            continue

        # Procesamiento de manos
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(img_rgb)

        target_label = CLASS_LABELS[current_index]
        target_display = DISPLAY_MAP[target_label]
        confidence = 0.0

        if results.multi_hand_landmarks:
            # Tomar A LO SUMO la primera mano detectada (consistencia con 42 features)
            hand_landmarks = results.multi_hand_landmarks[0]

            xs, ys = [], []
            features = []
            for lm in hand_landmarks.landmark:
                xs.append(lm.x)
                ys.append(lm.y)
                features.append(lm.x)
                features.append(lm.y)

            # Dibujar caja y landmarks
            x1 = int(min(xs) * W)
            y1 = int(min(ys) * H)
            x2 = int(max(xs) * W)
            y2 = int(max(ys) * H)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            mp_drawing.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS,
                mp_drawing_styles.get_default_hand_landmarks_style(),
                mp_drawing_styles.get_default_hand_connections_style(),
            )

            if len(features) == EXPECTED_LANDMARKS:
                features_np = np.array(features, dtype=np.float32)
                proba = predict_proba_adapter(features_np)
                pred_idx = int(np.argmax(proba))
                pred_label = LABELS_DICT[pred_idx]
                confidence = float(np.max(proba))

                # Mostrar predicción actual
                disp_pred = DISPLAY_MAP.get(pred_label, pred_label)
                cv2.putText(frame, f"Pred: {disp_pred} ({confidence*100:.1f}%)", (30, H-30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

                # Validar si coincide con la letra objetivo y supera umbral
                if pred_label == target_label and confidence >= THRESHOLD:
                    streak_frames += 1
                else:
                    streak_frames = 0

                # Si mantuvo la detección por N frames seguidos, avanzar
                if streak_frames >= STREAK_NEEDED:
                    current_index += 1
                    streak_frames = 0

                    if current_index >= len(CLASS_LABELS):
                        finished_time = time.time()
            else:
                # Longitud inesperada (p.ej., 2 manos o detección parcial)
                cv2.putText(frame, f"Features inesperadas: {len(features)}", (30, H-60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        # HUD superior con estado del juego
        elapsed = time.time() - start_time
        progress_txt = f"Progreso: {current_index}/{len(CLASS_LABELS)}"
        hud = f"Objetivo: {target_display}  |  Umbral: {int(THRESHOLD*100)}%  |  {progress_txt}  |  Tiempo: {format_elapsed(elapsed)}"
        cv2.putText(frame, hud, (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # Barra visual de confianza hacia el objetivo
        bar_w = 300
        filled = int(bar_w * max(0.0, min(confidence, 1.0)))
        cv2.rectangle(frame, (30, 60), (30 + bar_w, 80), (50, 50, 50), -1)
        cv2.rectangle(frame, (30, 60), (30 + filled, 80), (0, 200, 0), -1)
        cv2.rectangle(frame, (30, 60), (30 + bar_w, 80), (255, 255, 255), 1)
        cv2.putText(frame, f"{confidence*100:.0f}%", (35 + bar_w + 10, 77), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.imshow('Dactilología A→Z', frame)
        k = cv2.waitKey(1) & 0xFF
        if k in (ord('q'), ord('Q')):
            break
        if k in (ord('r'), ord('R')):
            # Reiniciar secuencia
            current_index = 0
            streak_frames = 0
            start_time = time.time()
            finished_time = None

    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    run_game()
