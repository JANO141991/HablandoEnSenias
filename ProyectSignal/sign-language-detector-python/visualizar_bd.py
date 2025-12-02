"""
Script para visualizar la base de datos de práctica
"""

import sqlite3
import os
from pathlib import Path
from datetime import datetime

# Obtener la ruta de la BD
script_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(script_dir, "practica_datos.db")

if not os.path.exists(db_path):
    print("❌ Base de datos no encontrada")
    exit()

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n" + "="*80)
    print("📊 BASE DE DATOS DE PRÁCTICA - VISUALIZACIÓN COMPLETA")
    print("="*80)
    
    # ====== TABLA DE USUARIOS ======
    print("\n" + "─"*80)
    print("👥 TABLA: USUARIO")
    print("─"*80)
    
    cursor.execute('SELECT * FROM Usuario')
    usuarios = cursor.fetchall()
    
    if usuarios:
        print(f"{'ID':<5} │ {'Nickname':<25} │ {'Fecha Registro':<25}")
        print("─" * 80)
        for usuario in usuarios:
            user_id, nickname, fecha_registro = usuario
            print(f"{user_id:<5} │ {nickname:<25} │ {fecha_registro:<25}")
    else:
        print("No hay usuarios registrados")
    
    # ====== TABLA DE SESIONES ======
    print("\n" + "─"*80)
    print("📋 TABLA: SESIÓN")
    print("─"*80)
    
    cursor.execute('''
        SELECT s.id, s.usuario_id, u.nickname, s.fecha, s.tiempo_total_ms
        FROM Sesion s
        JOIN Usuario u ON s.usuario_id = u.id
        ORDER BY s.id DESC
    ''')
    sesiones = cursor.fetchall()
    
    if sesiones:
        print(f"{'ID':<5} │ {'Usuario ID':<12} │ {'Nickname':<20} │ {'Fecha':<20} │ {'Duración':<15}")
        print("─" * 80)
        for sesion in sesiones:
            sesion_id, usuario_id, nickname, fecha, tiempo_ms = sesion
            duracion_seg = tiempo_ms / 1000
            minutos = int(duracion_seg // 60)
            segundos = int(duracion_seg % 60)
            print(f"{sesion_id:<5} │ {usuario_id:<12} │ {nickname:<20} │ {fecha:<20} │ {minutos}m {segundos}s")
    else:
        print("No hay sesiones registradas")
    
    # ====== ESTADÍSTICAS GENERALES ======
    print("\n" + "─"*80)
    print("📈 ESTADÍSTICAS GENERALES")
    print("─"*80)
    
    cursor.execute('SELECT COUNT(*) FROM Usuario')
    total_usuarios = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM Sesion')
    total_sesiones = cursor.fetchone()[0]
    
    cursor.execute('SELECT SUM(tiempo_total_ms) FROM Sesion')
    tiempo_total = cursor.fetchone()[0] or 0
    tiempo_total_min = tiempo_total / 60000
    
    print(f"Total de usuarios: {total_usuarios}")
    print(f"Total de sesiones: {total_sesiones}")
    print(f"Tiempo total acumulado: {tiempo_total_min:.2f} minutos")
    
    # ====== RANKING DE USUARIOS ======
    print("\n" + "─"*80)
    print("🏆 RANKING DE USUARIOS (Top 10)")
    print("─"*80)
    
    cursor.execute('''
        SELECT 
            u.nickname,
            COUNT(s.id) as total_sesiones,
            AVG(s.tiempo_total_ms) as promedio_ms,
            MAX(s.fecha) as ultima_sesion
        FROM Usuario u
        LEFT JOIN Sesion s ON u.id = s.usuario_id
        GROUP BY u.id
        HAVING COUNT(s.id) > 0
        ORDER BY promedio_ms ASC
        LIMIT 10
    ''')
    
    ranking = cursor.fetchall()
    
    if ranking:
        print(f"{'Pos':<4} │ {'Nickname':<20} │ {'Sesiones':<10} │ {'Prom.':<12} │ {'Última Sesión':<20}")
        print("─" * 80)
        for idx, (nickname, total_ses, promedio_ms, ultima_ses) in enumerate(ranking, 1):
            promedio_seg = promedio_ms / 1000 if promedio_ms else 0
            print(f"{idx:<4} │ {nickname:<20} │ {total_ses:<10} │ {promedio_seg:.1f}s    │ {ultima_ses:<20}")
    else:
        print("No hay datos en el ranking")
    
    # ====== INFORMACIÓN DE LA BD ======
    print("\n" + "─"*80)
    print("📁 INFORMACIÓN DE LA BASE DE DATOS")
    print("─"*80)
    print(f"Ruta: {db_path}")
    print(f"Tamaño: {os.path.getsize(db_path) / 1024:.2f} KB")
    print(f"Última modificación: {datetime.fromtimestamp(os.path.getmtime(db_path)).strftime('%d/%m/%Y %H:%M:%S')}")
    
    print("\n" + "="*80 + "\n")
    
    conn.close()

except sqlite3.Error as e:
    print(f"❌ Error al acceder a la base de datos: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
