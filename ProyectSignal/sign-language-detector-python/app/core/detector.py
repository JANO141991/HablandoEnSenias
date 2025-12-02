import pickle
import cv2
import mediapipe as mp
import numpy as np
import os

class SignLanguageDetector:
    def __init__(self, static_image_mode=False, max_num_hands=2, min_detection_confidence=0.3):
        """
        Inicializa el detector de señas.
        """
        self.model = None
        self.scaler = None
        self.labels_dict = {}
        
        self._load_model()
        
        # Configuración de MediaPipe
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=static_image_mode,
            min_detection_confidence=min_detection_confidence,
            max_num_hands=max_num_hands
        )
        
        self.expected_landmarks = 42 # 21 landmarks * 2 coords (x, y)

    def _load_model(self):
        """Carga el modelo desde la ruta configurada o busca fallback."""
        model_path = None
        try:
            from config import MODEL_PATH
            if os.path.exists(MODEL_PATH):
                model_path = str(MODEL_PATH)
        except ImportError:
            pass
            
        if model_path is None:
            # Fallback: buscar en assets local o root
            base_dir = os.path.dirname(os.path.abspath(__file__))
            candidates = [
                os.path.join(base_dir, "..", "..", "assets", "model.p"),
                os.path.join(base_dir, "..", "..", "model.p"),
                "model.p"
            ]
            for c in candidates:
                if os.path.exists(c):
                    model_path = c
                    break
        
        if model_path is None:
            raise FileNotFoundError("No se encontró model.p. Asegúrate de que el archivo del modelo exista en 'assets/'.")

        print(f"Cargando modelo desde: {model_path}")
        with open(model_path, 'rb') as f:
            model_dict = pickle.load(f)
            
        self.model = model_dict['model']
        self.scaler = model_dict['scaler']
        label_map = model_dict['label_map']
        self.labels_dict = {v: k for k, v in label_map.items()}

    def process_frame(self, frame):
        """
        Procesa un frame de video, detecta manos y realiza predicción.
        
        Args:
            frame: Imagen BGR de OpenCV.
            
        Returns:
            tuple: (prediction_label, confidence, annotated_frame)
            - prediction_label: Caracter predicho (str) o None si no hay detección válida.
            - confidence: Confianza de la predicción (0.0 a 1.0) o 0.0.
            - annotated_frame: Frame con landmarks dibujados.
        """
        H, W, _ = frame.shape
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(img_rgb)
        
        prediction_label = None
        confidence = 0.0
        
        if results.multi_hand_landmarks:
            data_aux = []
            x_ = []
            y_ = []
            
            # Procesar la primera mano detectada (o lógica para múltiples si se requiere)
            # Por ahora, recolectamos todas las landmarks para bounding box, 
            # pero para predicción usamos la lógica de aplanar.
            # NOTA: El modelo actual parece esperar 42 features (una sola mano).
            # Si hay dos manos, MediaPipe devuelve lista.
            # Tomaremos la primera mano para predicción para evitar errores de shape.
            
            hand_landmarks = results.multi_hand_landmarks[0]
            
            # Dibujar todas las manos
            for hl in results.multi_hand_landmarks:
                self.mp_drawing.draw_landmarks(
                    frame,
                    hl,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style()
                )
            
            # Extraer features de la primera mano
            for i in range(len(hand_landmarks.landmark)):
                x = hand_landmarks.landmark[i].x
                y = hand_landmarks.landmark[i].y
                x_.append(x)
                y_.append(y)

            # Normalizar coordenadas relativas al bounding box (IGUAL QUE EN ENTRENAMIENTO)
            for i in range(len(hand_landmarks.landmark)):
                x = hand_landmarks.landmark[i].x
                y = hand_landmarks.landmark[i].y
                data_aux.append(x - min(x_))
                data_aux.append(y - min(y_))
            
            # Bounding box
            x1 = int(min(x_) * W) - 10
            y1 = int(min(y_) * H) - 10
            x2 = int(max(x_) * W) + 10
            y2 = int(max(y_) * H) + 10
            
            # Validar features
            if len(data_aux) == self.expected_landmarks:
                features = np.array(data_aux).reshape(1, -1)
                features = self.scaler.transform(features)
                
                # Predecir
                probs = self.model.predict_proba(features)[0]
                pred_idx = np.argmax(probs)
                confidence = probs[pred_idx]
                prediction_label = self.labels_dict[pred_idx]
                
                # Dibujar rectángulo y texto
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, f"{prediction_label} ({confidence*100:.1f}%)", 
                           (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 
                           1.0, (0, 255, 0), 2, cv2.LINE_AA)
                           
        return prediction_label, confidence, frame
