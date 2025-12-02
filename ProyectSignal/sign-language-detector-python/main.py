import sys
import os

# Asegurar que el directorio raíz está en el path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.ui.main_menu import main

if __name__ == "__main__":
    main()
