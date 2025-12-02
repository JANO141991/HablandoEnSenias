import cv2
import numpy as np

def show_dictionary():
    # Lista de señas soportadas
    signs = [
        'A','B','C','D','E','F','G','H','I','J','K','L','M',
        'N','Ñ','O','P','Q','R','S','T','U','V','W','X','Y','Z'
    ]
    
    # Crear una imagen negra para mostrar el texto
    height = 600
    width = 800
    img = np.zeros((height, width, 3), dtype=np.uint8)
    
    # Título
    cv2.putText(img, "DICCIONARIO DE SEÑAS", (250, 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    cv2.putText(img, "Presiona Q para volver", (280, 550), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 1)

    # Dibujar las letras en una cuadrícula
    start_x = 50
    start_y = 100
    col_width = 100
    row_height = 60
    
    for i, sign in enumerate(signs):
        row = i // 8
        col = i % 8
        
        x = start_x + col * col_width
        y = start_y + row * row_height
        
        cv2.putText(img, sign, (x, y), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    while True:
        cv2.imshow('Diccionario', img)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
    cv2.destroyAllWindows()
