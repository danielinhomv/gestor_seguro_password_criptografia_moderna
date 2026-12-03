"""Demostración para defensa del proyecto"""
from gestor import Vault, FileStorage, generate_salt, derive_master_key, KdfParams
from pathlib import Path
import json

print("=" * 60)
print("DEMOSTRACIÓN: GESTOR SEGURO DE CONTRASEÑAS")
print("=" * 60)

# 1. Primitivas criptográficas
print("\n1. PRIMITIVAS CRIPTOGRÁFICAS")
print("-" * 40)

# Sal aleatoria
sal = generate_salt()
print(f"Sal generada: {sal.hex()[:32]}... ({len(sal)} bytes)")

# Derivación de clave
params = KdfParams.new("argon2id")
print(f"Algoritmo KDF: {params.algorithm}")
print(f"Parámetros: t={params.time_cost}, m={params.memory_cost}KiB, p={params.parallelism}")

master_key = derive_master_key("DemoPassword2024!", params)
print(f"Clave maestra: {master_key.hex()[:32]}... ({len(master_key)} bytes)")

# 2. Crear bóveda
print("\n2. CREAR BÓVEDA")
print("-" * 40)

demo_path = Path("demo_vault.json")
if demo_path.exists():
    demo_path.unlink()

storage = FileStorage(demo_path)
with Vault.create(storage, "MiPasswordSegura2024!") as vault:
    print(f"Bóveda creada: {demo_path}")
    
    # 3. Añadir contraseñas
    print("\n3. AÑADIR CONTRASEÑAS")
    print("-" * 40)
    
    id1 = vault.add_entry("github.com", "usuario_demo", "Github_Pass_123!", "Cuenta principal")
    print(f"✓ Añadida: github.com (ID: {id1[:8]}...)")
    
    id2 = vault.add_entry("gmail.com", "demo@gmail.com", "Gmail_Pass_456!", "")
    print(f"✓ Añadida: gmail.com (ID: {id2[:8]}...)")
    
    id3 = vault.add_entry("facebook.com", "demo_user", "FB_Pass_789!", "Red social")
    print(f"✓ Añadida: facebook.com (ID: {id3[:8]}...)")

# 4. Mostrar contenido del archivo (cifrado)
print("\n4. CONTENIDO EN DISCO (cifrado)")
print("-" * 40)

with open(demo_path, 'r') as f:
    vault_data = json.load(f)
    print(f"Formato: {vault_data['format']}")
    print(f"Algoritmo: {vault_data['kdf']['algorithm']}")
    print(f"Sal: {vault_data['kdf']['salt'][:20]}...")
    print(f"DEK envuelta: {vault_data['wrapped_key'][:30]}...")
    print(f"Entradas cifradas: {len(vault_data['entries'])}")
    for entry_id, blob in list(vault_data['entries'].items())[:1]:
        print(f"  - {entry_id[:16]}...: {blob[:40]}...")

# 5. Recuperar contraseñas
print("\n5. RECUPERAR CONTRASEÑAS")
print("-" * 40)

with Vault.open(storage, "MiPasswordSegura2024!") as vault:
    print("✓ Bóveda abierta correctamente")
    
    entries = vault.list_entries()
    for entry in entries:
        full = vault.get_entry(entry['id'])
        print(f"\n  Sitio: {full['site']}")
        print(f"  Usuario: {full['username']}")
        print(f"  Contraseña: {full['password']}")
        if full.get('notes'):
            print(f"  Notas: {full['notes']}")

# 6. Buscar
print("\n6. BUSCAR CONTRASEÑAS")
print("-" * 40)

with Vault.open(storage, "MiPasswordSegura2024!") as vault:
    resultados = vault.find("git")
    print(f"Búsqueda de 'git': {len(resultados)} resultado(s)")
    for r in resultados:
        print(f"  - {r['site']}: {r['username']}")

# 7. Cambiar contraseña maestra
print("\n7. CAMBIAR CONTRASEÑA MAESTRA")
print("-" * 40)

print("Contraseña antigua: MiPasswordSegura2024!")
with Vault.open(storage, "MiPasswordSegura2024!") as vault:
    vault.change_master_password("NuevaPasswordMegaSegura2024!")
    print("✓ Contraseña maestra cambiada")

print("\nIntentando abrir con contraseña ANTIGUA...")
try:
    Vault.open(storage, "MiPasswordSegura2024!")
    print("❌ ERROR: No debería funcionar")
except Exception as e:
    print(f"✓ Correcto: {type(e).__name__}")

print("\nAbriendo con contraseña NUEVA...")
with Vault.open(storage, "NuevaPasswordMegaSegura2024!") as vault:
    print("✓ Bóveda abierta correctamente")
    entries = vault.list_entries()
    print(f"✓ Contraseñas preservadas: {len(entries)}")

# 8. Verificar integridad
print("\n8. VERIFICAR INTEGRIDAD (manipulación)")
print("-" * 40)

# Manipular archivo
with open(demo_path, 'rb') as f:
    data = bytearray(f.read())

print("Modificando 1 byte en el archivo...")
data[500] ^= 1  # Flip un bit

with open(demo_path, 'wb') as f:
    f.write(data)

print("Intentando abrir bóveda manipulada...")
try:
    Vault.open(storage, "NuevaPasswordMegaSegura2024!")
    print("❌ ERROR: No debería funcionar")
except Exception as e:
    print(f"✓ Correcto: {type(e).__name__} - Manipulación detectada")

print("\n" + "=" * 60)
print("DEMOSTRACIÓN COMPLETADA")
print("=" * 60)

# Limpiar
demo_path.unlink()
print("\nArchivo de demostración eliminado.")
