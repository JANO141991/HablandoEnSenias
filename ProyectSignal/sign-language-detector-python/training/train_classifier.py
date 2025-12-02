import os
import pickle
import numpy as np
import sys
from pathlib import Path
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC

# Importar configuración del proyecto
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
try:
    from config import DATA_STORAGE_DIR, ASSETS_DIR
    DATA_FILE = DATA_STORAGE_DIR / "data.pickle"
    MODEL_FILE = ASSETS_DIR / "model.p"
except ImportError:
    DATA_FILE = Path('data.pickle')
    MODEL_FILE = Path('model.p')

print(f"Cargando datos desde: {DATA_FILE}")

if not os.path.exists(DATA_FILE):
    print("Error: No se encontró el archivo de datos. Ejecuta create_dataset.py primero.")
    exit()

with open(DATA_FILE, 'rb') as f:
    data_dict = pickle.load(f)

raw_data = data_dict['data']
raw_labels = data_dict['labels']

# Filtrar datos inconsistentes para evitar caídas
data = []
labels = []
for i, item in enumerate(raw_data):
    if len(item) == 42:
        data.append(item)
        labels.append(raw_labels[i])

data = np.asarray(data)
labels = np.asarray(labels)

# Mapeo de etiquetas
unique_labels = sorted(list(set(labels)))
label_map = {label: idx for idx, label in enumerate(unique_labels)}
numeric_labels = [label_map[label] for label in labels]

print(f"Mapa de etiquetas: {label_map}")

# Normalizar
scaler = StandardScaler()
data = scaler.fit_transform(data)

# Split
X_train, X_test, y_train, y_test = train_test_split(data, numeric_labels, test_size=0.2, stratify=numeric_labels, random_state=42)

# Entrenar
print("Entrenando modelo SVM...")
model = SVC(kernel='linear', probability=True)
model.fit(X_train, y_train)

# Evaluar
accuracy = model.score(X_test, y_test)
print(f"Precisión del modelo: {accuracy * 100:.2f}%")

# Guardar
print(f"Guardando modelo en: {MODEL_FILE}")
with open(MODEL_FILE, 'wb') as f:
    pickle.dump({'model': model, 'scaler': scaler, 'label_map': label_map}, f)

print("Modelo guardado exitosamente.")
