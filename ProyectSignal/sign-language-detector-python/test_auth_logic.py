import os
from database import PracticeDatabase

def test_authentication():
    print("=== INICIANDO PRUEBAS DE AUTENTICACIÓN ===")
    
    # Usar una BD temporal o limpiar el usuario de prueba
    db = PracticeDatabase()
    
    test_user = "UsuarioPrueba"
    test_pass = "1234"
    wrong_pass = "0000"
    
    print(f"\n1. Intentando registrar usuario nuevo: {test_user}")
    # Primero asegurarnos que no exista (o si existe, que la pass sea la correcta para la prueba)
    # Para esta prueba simple, intentaremos loguear.
    
    user_id, error = db.login_or_register(test_user, test_pass)
    
    if user_id:
        print(f"✅ Éxito: Usuario registrado/logueado con ID {user_id}")
    else:
        print(f"❌ Error inesperado: {error}")
        
    print(f"\n2. Intentando login con contraseña INCORRECTA: {wrong_pass}")
    user_id_fail, error_fail = db.login_or_register(test_user, wrong_pass)
    
    if user_id_fail is None and error_fail == "Contraseña incorrecta":
        print(f"✅ Éxito: El sistema rechazó la contraseña incorrecta.")
    else:
        print(f"❌ Fallo: Se permitió el acceso o el error fue distinto. Resultado: {user_id_fail}, {error_fail}")

    print(f"\n3. Intentando login con contraseña CORRECTA: {test_pass}")
    user_id_ok, error_ok = db.login_or_register(test_user, test_pass)
    
    if user_id_ok:
        print(f"✅ Éxito: Login correcto.")
    else:
        print(f"❌ Fallo: No se pudo loguear con la contraseña correcta. Error: {error_ok}")

    print("\n=== PRUEBAS FINALIZADAS ===")

if __name__ == "__main__":
    test_authentication()
