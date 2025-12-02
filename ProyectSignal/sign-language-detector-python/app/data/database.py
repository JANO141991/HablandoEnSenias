"""
Módulo de base de datos para gestionar las sesiones de práctica usando Firebase Firestore
"""

import os
import random
import string
from datetime import datetime
import firebase_admin
from firebase_admin import credentials
from firebase_admin import firestore

class PracticeDatabase:
    """Gestiona la base de datos Firestore"""
    
    _initialized = False

    def __init__(self):
        """Inicializa la conexión a Firebase"""
        if not PracticeDatabase._initialized:
            try:
                # Buscar credenciales
                cred_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'firebase_credentials.json')
                cred_path = os.path.abspath(cred_path)
                
                if not os.path.exists(cred_path):
                    print(f"ERROR CRÍTICO: No se encontró {cred_path}")
                    # Fallback para desarrollo sin credenciales (evita crash inmediato, pero no funcionará)
                    return

                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
                PracticeDatabase._initialized = True
                print("Firebase inicializado correctamente.")
            except ValueError:
                # Ya inicializado
                PracticeDatabase._initialized = True
            except Exception as e:
                print(f"Error inicializando Firebase: {e}")

        try:
            self.db = firestore.client()
        except Exception as e:
            print(f"Error conectando cliente Firestore: {e}")
            self.db = None

    def login_or_register(self, nickname, password, codigo_grupo=None, rol_registro='estudiante'):
        """
        Intenta loguear o registrar un usuario.
        Returns: (user_id, error_message, rol)
        Nota: user_id ahora será el ID del documento de Firestore (string).
        """
        if not self.db:
            return None, "No hay conexión a base de datos", None

        try:
            nickname = nickname.strip()
            password = password.strip()
            
            # Buscar usuario por nickname
            users_ref = self.db.collection('usuarios')
            query = users_ref.where('nickname_lower', '==', nickname.lower()).limit(1).stream()
            
            user_doc = None
            for doc in query:
                user_doc = doc
                break
            
            if user_doc:
                # Usuario existe
                data = user_doc.to_dict()
                stored_password = data.get('password')
                rol = data.get('rol', 'estudiante')
                user_id = user_doc.id
                
                if stored_password is None:
                    # Primera vez (migración o similar), setear password
                    users_ref.document(user_id).update({'password': password})
                elif stored_password != password:
                    return None, "Contraseña incorrecta", None
                
                # Actualizar grupo si se provee
                if codigo_grupo and rol == 'estudiante':
                    self._join_group_by_code(user_id, codigo_grupo)

                return user_id, None, rol
            else:
                # Usuario nuevo
                new_user_data = {
                    'nickname': nickname,
                    'nickname_lower': nickname.lower(), # Para búsquedas case-insensitive
                    'password': password,
                    'rol': rol_registro,
                    'fecha_registro': firestore.SERVER_TIMESTAMP,
                    'grupo_id': None
                }
                
                # Crear documento
                update_time, user_ref = users_ref.add(new_user_data)
                user_id = user_ref.id
                
                # Unir a grupo si corresponde
                if codigo_grupo and rol_registro == 'estudiante':
                    self._join_group_by_code(user_id, codigo_grupo)
                
                return user_id, None, rol_registro
                
        except Exception as e:
            print(f"Error en login Firebase: {e}")
            return None, f"Error de conexión: {e}", None

    def _join_group_by_code(self, user_id, codigo):
        """Helper para unir usuario a grupo"""
        try:
            groups_ref = self.db.collection('grupos')
            query = groups_ref.where('codigo_acceso', '==', codigo).limit(1).stream()
            
            group_id = None
            for doc in query:
                group_id = doc.id
                break
            
            if group_id:
                self.db.collection('usuarios').document(user_id).update({'grupo_id': group_id})
                return True
        except Exception as e:
            print(f"Error uniendo a grupo: {e}")
        return False

    def create_group(self, profesor_id, nombre_grupo):
        """Crea un nuevo grupo y devuelve su código de acceso"""
        if not self.db: return None
        
        codigo = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        
        try:
            group_data = {
                'nombre': nombre_grupo,
                'codigo_acceso': codigo,
                'profesor_id': profesor_id,
                'fecha_creacion': firestore.SERVER_TIMESTAMP
            }
            self.db.collection('grupos').add(group_data)
            return codigo
        except Exception as e:
            print(f"Error creando grupo: {e}")
            return None

    def get_profesor_groups(self, profesor_id):
        """Obtiene los grupos creados por un profesor"""
        if not self.db: return []
        
        try:
            groups_ref = self.db.collection('grupos')
            query = groups_ref.where('profesor_id', '==', profesor_id).stream()
            
            grupos = []
            for doc in query:
                data = doc.to_dict()
                # Contar alumnos (esto puede ser lento si hay muchos, idealmente usar contadores denormalizados)
                # Por simplicidad ahora hacemos query count
                users_query = self.db.collection('usuarios').where('grupo_id', '==', doc.id).count()
                # Nota: count() es una agregación soportada en versiones recientes de SDK
                # Si falla, usar len(list(...)) o mantener contador en grupo
                try:
                    count_result = users_query.get()
                    num_alumnos = count_result[0][0].value # Ajustar según versión SDK
                except:
                    # Fallback simple
                    num_alumnos = 0 
                
                # Formato compatible con UI anterior: (id, nombre, codigo, num_alumnos)
                grupos.append((doc.id, data.get('nombre'), data.get('codigo_acceso'), num_alumnos))
            
            return grupos
        except Exception as e:
            print(f"Error obteniendo grupos: {e}")
            return []

    def save_session(self, nickname, tiempo_ms, ultima_letra=None, modo='juego_cronometrado', detalles=None):
        """Guarda una sesión y sus detalles métricos."""
        if not self.db: return False
        
        try:
            # Necesitamos el ID del usuario, no solo el nickname
            # Podríamos cachearlo, pero por seguridad buscamos
            users_ref = self.db.collection('usuarios')
            query = users_ref.where('nickname_lower', '==', nickname.lower()).limit(1).stream()
            
            user_id = None
            for doc in query:
                user_id = doc.id
                break
            
            if not user_id:
                print(f"Usuario {nickname} no encontrado.")
                return False

            session_data = {
                'usuario_id': user_id,
                'nickname': nickname, # Denormalización útil para dashboards
                'fecha': firestore.SERVER_TIMESTAMP,
                'fecha_str': datetime.now().strftime("%Y-%m-%d %H:%M:%S"), # Para compatibilidad UI
                'tiempo_total_ms': tiempo_ms,
                'ultima_letra': ultima_letra,
                'modo': modo,
                'detalles': detalles or [] # Guardamos detalles como array en el mismo documento
            }
            
            self.db.collection('sesiones').add(session_data)
            print(f"Sesión guardada en Firebase para {nickname}")
            return True
        except Exception as e:
            print(f"Error guardando sesión: {e}")
            return False

    def log_app_event(self, nickname, tipo_evento, detalle=None):
        """Registra un evento técnico"""
        if not self.db: return
        
        try:
            event_data = {
                'nickname': nickname,
                'tipo_evento': tipo_evento,
                'detalle': detalle,
                'fecha': firestore.SERVER_TIMESTAMP,
                'version_app': "1.0.0"
            }
            self.db.collection('eventos').add(event_data)
        except Exception as e:
            print(f"Error logueando evento: {e}")

    def get_user_sessions(self, nickname):
        """Obtiene todas las sesiones de un usuario"""
        if not self.db: return []
        
        try:
            # Buscar por nickname directamente en sesiones (gracias a denormalización)
            sessions_ref = self.db.collection('sesiones')
            query = sessions_ref.where('nickname', '==', nickname).order_by('fecha', direction=firestore.Query.DESCENDING).limit(50).stream()
            
            sessions = []
            for doc in query:
                data = doc.to_dict()
                # Formato compatible: (fecha_str, tiempo_ms, ultima_letra, modo)
                sessions.append((
                    data.get('fecha_str', ''),
                    data.get('tiempo_total_ms', 0),
                    data.get('ultima_letra', '-'),
                    data.get('modo', 'Desconocido')
                ))
            return sessions
        except Exception as e:
            print(f"Error obteniendo sesiones: {e}")
            # Si falla por falta de índice compuesto (común en Firebase), intentar sin order_by o avisar
            print("Nota: Si es la primera vez, Firebase puede requerir crear un índice compuesto.")
            return []
    
    # Métodos legacy/compatibilidad que podrían no usarse pero evitan errores de importación
    def create_table(self): pass
    def _migrate_add_password(self): pass
    def _migrate_add_last_letter(self): pass
    def _migrate_add_role_and_mode(self): pass
    def _migrate_add_group_id(self): pass
