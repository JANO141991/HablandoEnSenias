from app.data.database import PracticeDatabase

# Instancia global de la base de datos
db = PracticeDatabase()

def login_user(nickname, password):
    """Intenta loguear o registrar al usuario."""
    return db.login_or_register(nickname, password)

def save_result(nickname, elapsed_time_seconds, last_letter=None):
    """Guarda un resultado de juego en la base de datos."""
    # Convertir a milisegundos para la BD
    ms = int(elapsed_time_seconds * 1000)
    db.save_session(nickname, ms, last_letter)

def get_history(nickname):
    """Obtiene la lista de resultados previos del usuario."""
    sessions = db.get_user_sessions(nickname)
    
    formatted_history = []
    for date, ms, last_letter, modo in sessions:
        # Formatear modo para que sea legible
        modo_fmt = modo.replace('_', ' ').capitalize()
        if modo == 'juego_cronometrado':
            modo_fmt = "Juego"
        elif modo.startswith('practica_letra_'):
            letra = modo.split('_')[-1]
            modo_fmt = f"Práctica {letra}"
            
        formatted_history.append({
            "date": date,
            "time_formatted": _format_time(ms / 1000),
            "last_letter": last_letter or "-",
            "mode": modo_fmt
        })
    return formatted_history

def _format_time(seconds):
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"
