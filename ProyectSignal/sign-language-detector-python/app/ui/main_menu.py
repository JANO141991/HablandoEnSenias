import customtkinter as ctk
import sys
import os
import webbrowser

# Permitir ejecución directa añadiendo el directorio raíz al path
if __name__ == "__main__":
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.core.game_logic import run_game
from app.core.practice_logic import run_free_practice, run_letter_practice
from app.ui.dictionary_view import show_dictionary
from app.core.history_logic import get_history, save_result, login_user
from app.data.database import PracticeDatabase
from config import DICTIONARY_PDF_PATH

# Variables globales de UI
app = None
frame_login = None
sidebar = None
frame_contenido = None
entry_usuario = None
entry_password = None
entry_codigo_grupo = None 
chk_profesor = None # Checkbox para modo profesor
lbl_codigo_grupo = None # Label dinámico
lbl_error = None
current_user = None
current_user_id = None 
current_user_role = None 
db = PracticeDatabase() 

CLAVE_MAESTRA_PROFESOR = "PROFE2025" # Clave secreta para registrarse como profesor

# --- Funciones de Lógica ---

def abrir_diccionario_pdf():
    """Abre el archivo PDF del diccionario localmente."""
    print(f"Abriendo diccionario: {DICTIONARY_PDF_PATH}")
    try:
        os.startfile(DICTIONARY_PDF_PATH)
    except Exception as e:
        print(f"Error al abrir PDF: {e}")

def minimizar_ventana():
    if app:
        app.iconify()

def restaurar_ventana():
    if app:
        app.deiconify()

def minimizar_y_ejecutar(funcion):
    """Minimiza la app, ejecuta la función y restaura la app. Retorna el resultado de la función."""
    minimizar_ventana()
    res = funcion()
    restaurar_ventana()
    return res

def ejecutar_juego():
    global current_user
    if not current_user:
        lbl_error.configure(text="Debes iniciar sesión primero.")
        return
        
    minimizar_ventana()
    # run_game ahora devuelve (tiempo, ultima_letra, detalles)
    resultado = run_game()
    restaurar_ventana()
    
    if resultado:
        tiempo, ultima_letra, detalles = resultado
        if tiempo is not None:
            db.save_session(current_user, int(tiempo * 1000), ultima_letra, modo='juego_cronometrado', detalles=detalles)
            print(f"Juego guardado: {tiempo:.2f}s, Progreso: {ultima_letra}")

def toggle_modo_profesor():
    """Cambia la interfaz según si es modo profesor o alumno"""
    es_profe = chk_profesor.get()
    if es_profe:
        lbl_codigo_grupo.configure(text="Clave Maestra (Requerido)")
        entry_codigo_grupo.configure(placeholder_text="Clave para ser Profesor")
    else:
        lbl_codigo_grupo.configure(text="Código de Aula (Opcional)")
        entry_codigo_grupo.configure(placeholder_text="Ej: X8J2P")

def iniciar_sesion():
    global current_user, current_user_id, current_user_role
    nickname = entry_usuario.get().strip()
    password = entry_password.get().strip()
    codigo_o_clave = entry_codigo_grupo.get().strip()
    es_modo_profesor = chk_profesor.get()
    
    # Validación de contraseña
    if not (4 <= len(password) <= 6):
        lbl_error.configure(text="La contraseña debe tener entre 4 y 6 caracteres.")
        return
    
    if not password.isalnum():
        lbl_error.configure(text="La contraseña solo puede contener letras y números.")
        return
        
    if nickname:
        rol_solicitado = 'estudiante'
        codigo_grupo = codigo_o_clave
        
        # Lógica especial para registro de profesor
        if es_modo_profesor:
            if codigo_o_clave == CLAVE_MAESTRA_PROFESOR:
                rol_solicitado = 'profesor'
                codigo_grupo = None # Profesores no se unen a grupos al registrarse
            else:
                lbl_error.configure(text="Clave Maestra Incorrecta.")
                return

        user_id, error, rol = db.login_or_register(nickname, password, codigo_grupo, rol_registro=rol_solicitado)
        
        if user_id:
            current_user = nickname
            current_user_id = user_id
            current_user_role = rol
            lbl_error.configure(text="") # Limpiar error
            db.log_app_event(nickname, "LOGIN_EXITO", f"Rol: {rol}")
            mostrar_inicio()
        else:
            lbl_error.configure(text=error or "Error desconocido")
            db.log_app_event(nickname, "LOGIN_FALLIDO", error)
    else:
        lbl_error.configure(text="Por favor ingresa un usuario.")

def crear_nuevo_grupo():
    """Crea un nuevo grupo para el profesor"""
    dialog = ctk.CTkInputDialog(text="Nombre del Aula / Grupo:", title="Crear Aula")
    nombre = dialog.get_input()
    if nombre:
        codigo = db.create_group(current_user_id, nombre)
        if codigo:
            mostrar_gestion_aulas() # Recargar
        else:
            print("Error al crear grupo")

# --- Funciones de Navegación (Cambio de Pantalla) ---

def limpiar_contenido():
    """Elimina todos los widgets del área de contenido."""
    for widget in frame_contenido.winfo_children():
        widget.destroy()

def mostrar_login():
    """Muestra la pantalla de inicio de sesión."""
    sidebar.pack_forget()
    frame_contenido.pack_forget()
    
    frame_login.pack(fill="both", expand=True)
    
    # Limpiar campos
    entry_usuario.delete(0, 'end')
    entry_password.delete(0, 'end')
    entry_codigo_grupo.delete(0, 'end')
    chk_profesor.deselect()
    toggle_modo_profesor() # Resetear labels
    lbl_error.configure(text="")

def mostrar_inicio():
    frame_login.pack_forget()
    sidebar.pack(side="left", fill="y")
    frame_contenido.pack(side="right", fill="both", expand=True)
    
    # Actualizar menú lateral según rol
    actualizar_sidebar()
    
    limpiar_contenido()
    
    ctk.CTkLabel(frame_contenido, text=f"Bienvenido, {current_user}", font=("Arial", 30, "bold")).pack(pady=40)
    ctk.CTkLabel(frame_contenido, text=f"Rol: {current_user_role}", font=("Arial", 14)).pack(pady=5)
    ctk.CTkLabel(frame_contenido, text="Selecciona una opción del menú").pack(pady=10)
    
    ctk.CTkButton(frame_contenido, text="Ver Diccionario", 
                  command=lambda: minimizar_y_ejecutar(abrir_diccionario_pdf),
                  height=50).pack(pady=50)

def mostrar_practica():
    limpiar_contenido()
    
    ctk.CTkLabel(frame_contenido, text="Modo Práctica", font=("Arial", 25, "bold")).pack(pady=30)
    
    def accion_practica_libre():
        abrir_diccionario_pdf()
        minimizar_y_ejecutar(run_free_practice)

    ctk.CTkButton(frame_contenido, text="Práctica Libre", 
                  command=accion_practica_libre,
                  height=60, width=250).pack(pady=10)
                  
    def accion_juego():
        abrir_diccionario_pdf()
        ejecutar_juego()

    ctk.CTkButton(frame_contenido, text="Práctica Temporizada (Juego)", 
                  command=accion_juego,
                  height=60, width=250).pack(pady=10)

    ctk.CTkButton(frame_contenido, text="Práctica por Letra", 
                  command=mostrar_seleccion_letra,
                  height=60, width=250).pack(pady=10)

def mostrar_seleccion_letra():
    limpiar_contenido()
    
    ctk.CTkLabel(frame_contenido, text="Selecciona una Letra", font=("Arial", 25, "bold")).pack(pady=20)
    
    # Frame para la cuadrícula de letras
    grid_frame = ctk.CTkFrame(frame_contenido, fg_color="transparent")
    grid_frame.pack(pady=10, padx=20)
    
    letras = [
        'A','B','C','D','E','F','G','H',
        'I','J','K','L','M','N','Ñ','O',
        'P','Q','R','S','T','U','V','W',
        'X','Y','Z'
    ]
    
    def crear_accion_letra(letra):
        def wrapper():
            abrir_diccionario_pdf()
            # Ejecutar práctica y capturar resultado
            res = minimizar_y_ejecutar(lambda: run_letter_practice(letra))
            
            if res:
                tiempo, target, success = res
                if current_user:
                    # Guardar sesión
                    db.save_session(
                        current_user, 
                        int(tiempo * 1000), 
                        ultima_letra=target if success else f"{target} (Incompleto)",
                        modo=f"practica_letra_{target}"
                    )
        return wrapper

    row = 0
    col = 0
    max_cols = 6
    
    for letra in letras:
        btn = ctk.CTkButton(grid_frame, text=letra, width=50, height=50, 
                            font=("Arial", 16, "bold"),
                            command=crear_accion_letra(letra))
        btn.grid(row=row, column=col, padx=5, pady=5)
        
        col += 1
        if col >= max_cols:
            col = 0
            row += 1
            
    ctk.CTkButton(frame_contenido, text="Volver", command=mostrar_practica, fg_color="#555555").pack(pady=20)

def mostrar_historial():
    global current_user
    limpiar_contenido()
    
    ctk.CTkLabel(frame_contenido, text=f"Historial de {current_user}", font=("Arial", 25, "bold")).pack(pady=20)
    
    # Frame con scroll para la lista
    scroll = ctk.CTkScrollableFrame(frame_contenido, width=500, height=300)
    scroll.pack(pady=10)
    
    # Cabecera
    header = ctk.CTkFrame(scroll)
    header.pack(fill="x", pady=2)
    ctk.CTkLabel(header, text="Fecha", width=150, font=("Arial", 12, "bold")).pack(side="left", padx=5)
    ctk.CTkLabel(header, text="Modo", width=100, font=("Arial", 12, "bold")).pack(side="left", padx=5)
    ctk.CTkLabel(header, text="Tiempo", width=80, font=("Arial", 12, "bold")).pack(side="left", padx=5)
    ctk.CTkLabel(header, text="Progreso", width=80, font=("Arial", 12, "bold")).pack(side="left", padx=5)

    historial = get_history(current_user)
    if not historial:
        ctk.CTkLabel(scroll, text="No hay registros.").pack(pady=10)
    else:
        for item in historial:
            fila = ctk.CTkFrame(scroll)
            fila.pack(fill="x", pady=2)
            ctk.CTkLabel(fila, text=f"{item['date']}", width=150).pack(side="left", padx=5)
            ctk.CTkLabel(fila, text=f"{item.get('mode', '-')}", width=100).pack(side="left", padx=5)
            ctk.CTkLabel(fila, text=f"{item['time_formatted']}", width=80).pack(side="left", padx=5)
            ctk.CTkLabel(fila, text=f"{item['last_letter']}", width=80).pack(side="left", padx=5)

def mostrar_gestion_aulas():
    """Pantalla para que el profesor gestione sus aulas"""
    limpiar_contenido()
    
    ctk.CTkLabel(frame_contenido, text="Gestión de Aulas", font=("Arial", 25, "bold")).pack(pady=20)
    
    ctk.CTkButton(frame_contenido, text="Crear Nueva Aula", command=crear_nuevo_grupo).pack(pady=10)
    
    # Lista de aulas
    scroll = ctk.CTkScrollableFrame(frame_contenido, width=500, height=300)
    scroll.pack(pady=10)
    
    header = ctk.CTkFrame(scroll)
    header.pack(fill="x", pady=2)
    ctk.CTkLabel(header, text="Nombre Aula", width=150, font=("Arial", 12, "bold")).pack(side="left", padx=5)
    ctk.CTkLabel(header, text="Código Acceso", width=100, font=("Arial", 12, "bold")).pack(side="left", padx=5)
    ctk.CTkLabel(header, text="Alumnos", width=80, font=("Arial", 12, "bold")).pack(side="left", padx=5)
    
    grupos = db.get_profesor_groups(current_user_id)
    
    if not grupos:
        ctk.CTkLabel(scroll, text="No tienes aulas creadas.").pack(pady=10)
    else:
        for grp in grupos:
            # grp: (id, nombre, codigo, num_alumnos)
            fila = ctk.CTkFrame(scroll)
            fila.pack(fill="x", pady=2)
            ctk.CTkLabel(fila, text=grp[1], width=150).pack(side="left", padx=5)
            
            # Código copiable (o al menos visible claramente)
            entry_code = ctk.CTkEntry(fila, width=100)
            entry_code.insert(0, grp[2])
            entry_code.configure(state="readonly")
            entry_code.pack(side="left", padx=5)
            
            ctk.CTkLabel(fila, text=str(grp[3]), width=80).pack(side="left", padx=5)

def cerrar_sesion():
    global current_user, current_user_id, current_user_role
    current_user = None
    current_user_id = None
    current_user_role = None
    mostrar_login()

def salir():
    db.log_app_event(current_user, "APP_CIERRE")
    app.destroy()
    sys.exit()

def actualizar_sidebar():
    """Reconstruye el sidebar según el rol"""
    for widget in sidebar.winfo_children():
        widget.destroy()
        
    ctk.CTkLabel(sidebar, text="Sign Detector", font=("Arial", 20, "bold")).pack(pady=30)
    
    ctk.CTkButton(sidebar, text="Inicio", command=mostrar_inicio, fg_color="transparent", border_width=1).pack(fill="x", padx=10, pady=10)
    ctk.CTkButton(sidebar, text="Práctica", command=mostrar_practica, fg_color="transparent", border_width=1).pack(fill="x", padx=10, pady=10)
    ctk.CTkButton(sidebar, text="Historial", command=mostrar_historial, fg_color="transparent", border_width=1).pack(fill="x", padx=10, pady=10)
    
    # Opción extra para profesores
    if current_user_role == 'profesor':
        ctk.CTkButton(sidebar, text="Gestionar Aulas", command=mostrar_gestion_aulas, fg_color="#2B547E", hover_color="#1F3C5A").pack(fill="x", padx=10, pady=10)
    
    ctk.CTkButton(sidebar, text="Cerrar Sesión", command=cerrar_sesion, fg_color="#444444", hover_color="#666666").pack(side="bottom", fill="x", padx=10, pady=10)
    ctk.CTkButton(sidebar, text="Salir", command=salir, fg_color="#550000", hover_color="#880000").pack(side="bottom", fill="x", padx=10, pady=10)

def main():
    global app, frame_login, sidebar, frame_contenido, entry_usuario, entry_password, entry_codigo_grupo, lbl_error, chk_profesor, lbl_codigo_grupo
    
    # Configuración inicial
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    
    app = ctk.CTk()
    app.geometry("800x600") 
    app.title("Detector de Señas")
    app.resizable(True, True)
    
    # Registrar inicio de app
    db.log_app_event(None, "APP_INICIO")
    
    # --- Interfaz Gráfica (Layout) ---
    
    # Frame de Login (pantalla completa inicial)
    frame_login = ctk.CTkFrame(app)
    ctk.CTkLabel(frame_login, text="Detector de Señas", font=("Arial", 40, "bold")).pack(pady=40)
    
    ctk.CTkLabel(frame_login, text="Usuario", font=("Arial", 14)).pack(pady=5)
    entry_usuario = ctk.CTkEntry(frame_login, width=200, placeholder_text="Nickname")
    entry_usuario.pack(pady=5)
    
    ctk.CTkLabel(frame_login, text="Contraseña (4-6 caracteres)", font=("Arial", 14)).pack(pady=5)
    entry_password = ctk.CTkEntry(frame_login, width=200, placeholder_text="Password", show="*")
    entry_password.pack(pady=5)
    
    lbl_codigo_grupo = ctk.CTkLabel(frame_login, text="Código de Aula (Opcional)", font=("Arial", 14))
    lbl_codigo_grupo.pack(pady=5)
    entry_codigo_grupo = ctk.CTkEntry(frame_login, width=200, placeholder_text="Ej: X8J2P")
    entry_codigo_grupo.pack(pady=5)
    
    chk_profesor = ctk.CTkCheckBox(frame_login, text="Soy Profesor", command=toggle_modo_profesor)
    chk_profesor.pack(pady=10)
    
    lbl_error = ctk.CTkLabel(frame_login, text="", text_color="red")
    lbl_error.pack(pady=10)
    
    ctk.CTkButton(frame_login, text="Entrar / Registrar", command=iniciar_sesion).pack(pady=20)
    
    # 1. Menú Lateral (Izquierda) - Inicialmente oculto
    sidebar = ctk.CTkFrame(app, width=200, corner_radius=0)
    # El contenido se llena dinámicamente en actualizar_sidebar
    
    # 2. Área de Contenido (Derecha) - Inicialmente oculto
    frame_contenido = ctk.CTkFrame(app, corner_radius=0, fg_color="transparent")
    
    # Iniciar en pantalla de login
    mostrar_login()
    
    app.mainloop()

if __name__ == "__main__":
    main()
