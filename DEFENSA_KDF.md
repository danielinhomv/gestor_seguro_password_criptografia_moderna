# 🎓 DEFENSA: DERIVACIÓN DE CLAVES (KDF)

**Tema:** Argon2id, PBKDF2 y Sal (Salt)

---

## 📋 RESUMEN EJECUTIVO

Implementé un sistema de **derivación de claves adaptativas** usando:
- **Argon2id** como KDF principal (memory-hard)
- **PBKDF2-HMAC-SHA256** como alternativa compatible FIPS
- **Sal aleatoria** de 128 bits única por bóveda
- **Normalización NFKC** para evitar problemas Unicode
- **Validación de parámetros** para garantizar seguridad mínima

---

## 🏗️ ARQUITECTURA DEL MÓDULO KDF

### Ubicación
**Archivo:** `gestor/kdf.py` (111 líneas)

### Responsabilidades
1. Generar sal criptográficamente segura
2. Derivar clave maestra (256 bits) desde contraseña
3. Separar clave maestra en subclaves (HKDF)
4. Validar parámetros de seguridad

### Flujo General

```
Contraseña usuario: "MiPassword123"
         ↓
   Normalización NFKC
         ↓
    Sal aleatoria (16 bytes)
         +
    Parámetros (t=3, m=64MB, p=4)
         ↓
    Argon2id / PBKDF2
         ↓
  Clave Maestra (32 bytes)
         ↓
      HKDF-SHA256
         ↓
  KEK_enc (32 bytes) + KEK_mac (32 bytes)
```

---

## 📦 CLASES Y MÉTODOS IMPLEMENTADOS

### 1. Clase `KdfParams` (Dataclass)

**Propósito:** Encapsular parámetros públicos de la KDF

```python
@dataclass(frozen=True)
class KdfParams:
    algorithm: str       # "argon2id" o "pbkdf2-sha256"
    salt: bytes         # 16 bytes aleatorios
    time_cost: int      # Argon2: iteraciones (default: 3)
    memory_cost: int    # Argon2: RAM en KiB (default: 65536 = 64 MB)
    parallelism: int    # Argon2: hilos CPU (default: 4)
    iterations: int     # PBKDF2: iteraciones (default: 600,000)
```

**Por qué inmutable (`frozen=True`):**
- Parámetros no deben cambiar después de crearse
- Seguridad: evita modificaciones accidentales

---

#### Método 1.1: `KdfParams.new(algorithm, **overrides)`

**Firma:**
```python
@classmethod
def new(cls, algorithm: str = ARGON2ID, **overrides) -> "KdfParams"
```

**Qué hace:**
1. Genera **sal aleatoria nueva** (16 bytes con `secrets.token_bytes()`)
2. Aplica valores por defecto según algoritmo
3. Permite override de parámetros
4. Valida que sean seguros
5. Retorna instancia de `KdfParams`

**Ejemplo de uso:**
```python
# Argon2id con defaults
params = KdfParams.new()

# PBKDF2 con más iteraciones
params = KdfParams.new("pbkdf2-sha256", iterations=1_000_000)
```

**Código clave:**
```python
params = replace(cls(algorithm=algorithm, salt=generate_salt()), **overrides)
params.validate()
return params
```

---

#### Método 1.2: `KdfParams.validate()`

**Firma:**
```python
def validate(self) -> None
```

**Qué hace:**
Verifica que los parámetros cumplan **mínimos de seguridad**:

| Algoritmo | Parámetro | Mínimo | Por qué |
|-----------|-----------|--------|---------|
| **Ambos** | `len(salt)` | 16 bytes | NIST SP 800-132 |
| **Argon2id** | `time_cost` | 1 | Al menos 1 iteración |
| **Argon2id** | `memory_cost` | 8192 KiB (8 MB) | Resistencia a GPU |
| **Argon2id** | `parallelism` | 1 | Al menos 1 hilo |
| **PBKDF2** | `iterations` | 100,000 | OWASP mínimo absoluto |

**Código clave:**
```python
if len(self.salt) < SALT_LEN:
    raise WeakParametersError("Sal demasiado corta")

if self.algorithm == ARGON2ID:
    for name, minimum in MIN_ARGON2.items():
        if getattr(self, name) < minimum:
            raise WeakParametersError(f"Argon2id: {name} < {minimum}")
```

**Por qué validar:**
- Evitar parámetros débiles que faciliten ataques
- Garantizar cumplimiento de estándares

---

#### Método 1.3: `KdfParams.to_dict()` y `from_dict()`

**Propósito:** Serialización para guardar en `vault.json`

**`to_dict()`:**
```python
def to_dict(self) -> dict:
    d = {
        "algorithm": self.algorithm,
        "salt": base64.b64encode(self.salt).decode("ascii")
    }
    if self.algorithm == ARGON2ID:
        d.update(time_cost=self.time_cost, memory_cost=self.memory_cost, ...)
    else:
        d["iterations"] = self.iterations
    return d
```

**`from_dict()`:**
```python
@classmethod
def from_dict(cls, d: dict) -> "KdfParams":
    kwargs = {
        "algorithm": d["algorithm"],
        "salt": base64.b64decode(d["salt"], validate=True)
    }
    # ... extraer otros parámetros
    params = cls(**kwargs)
    params.validate()  # Siempre validar al cargar
    return params
```

**Por qué base64:**
- JSON no soporta bytes directamente
- base64 convierte bytes → string seguro para JSON

---

### 2. Función `generate_salt(length=16)`

**Firma:**
```python
def generate_salt(length: int = SALT_LEN) -> bytes
```

**Qué hace:**
Genera sal criptográficamente segura usando **CSPRNG del sistema operativo**

**Código completo:**
```python
def generate_salt(length: int = SALT_LEN) -> bytes:
    if length < SALT_LEN:
        raise WeakParametersError(f"La sal debe tener al menos {SALT_LEN} bytes")
    return secrets.token_bytes(length)
```

**Por qué `secrets` y no `random`:**

| Módulo | Tipo | Uso |
|--------|------|-----|
| `random` | Pseudoaleatorio (PRNG) | Juegos, simulaciones |
| `secrets` | Criptográficamente seguro (CSPRNG) | Criptografía, tokens |

**Ejemplo:**
```python
# ❌ INSEGURO
salt = bytes([random.randint(0, 255) for _ in range(16)])

# ✅ SEGURO
salt = secrets.token_bytes(16)
```

**Por qué 128 bits (16 bytes):**
- 2^128 = 340 trillones de posibles sales
- Imposible precalcular rainbow tables
- Recomendación NIST SP 800-132

---

### 3. Función `_normalize_password(password)`

**Firma:**
```python
def _normalize_password(password: str) -> bytes
```

**Qué hace:**
Normaliza contraseña Unicode con **NFKC** y convierte a bytes UTF-8

**Código completo:**
```python
def _normalize_password(password: str) -> bytes:
    if not password:
        raise ValueError("La contraseña maestra no puede estar vacía")
    return unicodedata.normalize("NFKC", password).encode("utf-8")
```

**Por qué NFKC:**

**Problema:** Unicode permite representar el mismo carácter de múltiples formas:
```python
# Letra ñ precompuesta
"niño" = "n\u00f1o"

# Letra n + tilde combinante
"niño" = "nin\u0303o"
```

**Sin normalización:**
```python
contraseña1 = "niño"  # Precompuesta
contraseña2 = "niño"  # Combinante
derive(contraseña1) ≠ derive(contraseña2)  # ¡Claves diferentes!
```

**Con NFKC:**
```python
normalize("niño") == normalize("niño")  # Siempre igual
```

**Ejemplo real:**
```python
password = "Contraseña123!"
normalized = _normalize_password(password)
# normalized = b'Contrase\xc3\xb1a123!'
```

---

### 4. Función `derive_master_key(password, params)`

**Firma:**
```python
def derive_master_key(password: str, params: KdfParams) -> bytes
```

**Qué hace:**
Deriva clave maestra de 256 bits desde contraseña usando **Argon2id o PBKDF2**

**Código completo:**
```python
def derive_master_key(password: str, params: KdfParams) -> bytes:
    params.validate()
    secret = _normalize_password(password)
    
    if params.algorithm == ARGON2ID:
        return hash_secret_raw(
            secret=secret,
            salt=params.salt,
            time_cost=params.time_cost,
            memory_cost=params.memory_cost,
            parallelism=params.parallelism,
            hash_len=KEY_LEN,  # 32 bytes
            type=Type.ID       # Argon2id
        )
    
    # PBKDF2-HMAC-SHA256
    return hashlib.pbkdf2_hmac(
        "sha256",
        secret,
        params.salt,
        params.iterations,
        dklen=KEY_LEN  # 32 bytes
    )
```

**Flujo visual:**
```
"MiPassword123"
    ↓ _normalize_password()
b"MiPassword123"
    ↓ + sal (16 bytes)
Argon2id(secret, salt, t=3, m=64MB, p=4)
    ↓
clave_maestra (32 bytes = 256 bits)
```

---

### 5. Función `derive_subkeys(master_key, purpose)`

**Firma:**
```python
def derive_subkeys(master_key: bytes, purpose: bytes) -> tuple[bytes, bytes]
```

**Qué hace:**
Usa **HKDF-SHA256** para separar clave maestra en 2 subclaves independientes

**Código completo:**
```python
def derive_subkeys(master_key: bytes, purpose: bytes) -> tuple[bytes, bytes]:
    if len(master_key) != KEY_LEN:
        raise ValueError("La clave maestra debe medir 32 bytes")
    
    okm = HKDF(
        algorithm=hashes.SHA256(),
        length=2 * KEY_LEN,  # 64 bytes
        salt=None,
        info=HKDF_INFO_PREFIX + purpose  # "gestor-seguro/v1/" + purpose
    ).derive(master_key)
    
    return okm[:32], okm[32:]  # (enc_key, mac_key)
```

**Por qué separar claves:**
- **NUNCA** usar misma clave para cifrar Y autenticar
- Separación de dominio: cada clave tiene un propósito único
- HKDF es estándar RFC 5869

**Ejemplo:**
```python
master = derive_master_key("pass123", params)
# master = a1b2c3d4e5... (32 bytes)

enc_key, mac_key = derive_subkeys(master, b"key-encryption-key")
# enc_key = f7g8h9i0... (32 bytes) para AES
# mac_key = j1k2l3m4... (32 bytes) para HMAC
```

---

## 🔐 DECISIONES CRIPTOGRÁFICAS

### ¿Por qué Argon2id?

| Característica | Beneficio |
|----------------|-----------|
| **Memory-hard** | Requiere 64 MB RAM → resistente a GPU/ASIC |
| **Time-hard** | Iteraciones configurables → ajustable |
| **Hybrid** | Argon2id = Argon2i (side-channel) + Argon2d (GPU) |
| **Estándar** | Winner Password Hashing Competition 2015 |
| **OWASP 2023+** | Recomendación oficial |

**Configuración elegida:**
```python
DEFAULT_ARGON2 = {
    "time_cost": 3,          # 3 iteraciones
    "memory_cost": 65536,    # 64 MB (64 × 1024 KiB)
    "parallelism": 4         # 4 hilos CPU
}
```

**Tiempo de derivación:** ~200ms (hace probar 1M contraseñas = 55 horas)

---

### ¿Por qué PBKDF2 como alternativa?

| Ventaja | Descripción |
|---------|-------------|
| **Compatible FIPS** | Aprobado NIST SP 800-132 |
| **Amplia adopción** | Implementado en todas las librerías |
| **Sin dependencias extras** | Parte de `hashlib` (stdlib Python) |

**Configuración elegida:**
```python
DEFAULT_PBKDF2_ITERATIONS = 600_000  # OWASP 2023: mínimo 600k
```

**Desventaja vs Argon2id:**
- No es memory-hard → más vulnerable a GPU

---

### ¿Por qué sal aleatoria?

**Sin sal (vulnerable):**
```
Usuario A: "password123" → SHA256 → a1b2c3d4...
Usuario B: "password123" → SHA256 → a1b2c3d4... (¡igual!)
```
→ Atacante precalcula hashes (rainbow tables)

**Con sal (seguro):**
```
Usuario A: "password123" + sal_A → Argon2id → e5f6g7h8...
Usuario B: "password123" + sal_B → Argon2id → i9j0k1l2... (diferente)
```
→ Rainbow tables no sirven

**Sal de 128 bits:**
- 2^128 sales posibles
- Imposible precalcular todas

---

### Diferencia Argon2id vs PBKDF2

| Aspecto | Argon2id | PBKDF2 |
|---------|----------|--------|
| **Año** | 2015 | 2000 |
| **Memory-hard** | ✅ Sí (64 MB) | ❌ No (~1 KB) |
| **Resistencia GPU** | ⭐⭐⭐⭐⭐ Excelente | ⭐⭐⭐ Media |
| **Resistencia ASIC** | ⭐⭐⭐⭐⭐ Excelente | ⭐⭐ Baja |
| **Tiempo (~200ms)** | ✅ Configurable | ✅ Configurable |
| **Estándar** | OWASP 2023+ | NIST, FIPS |
| **Uso** | **Recomendado** | Alternativa compatible |

**Conclusión:** Argon2id es superior, PBKDF2 para compatibilidad.

---

## 🎯 FLUJO COMPLETO: CREAR BÓVEDA

```
1. Usuario ingresa: "MiPassword2024!"
        ↓
2. KdfParams.new(ARGON2ID)
   ├─> generate_salt() → sal = secrets.token_bytes(16)
   │   • sal = 0x9a7f3c2e... (16 bytes únicos)
   └─> params = KdfParams(algorithm="argon2id", salt=sal, t=3, m=65536, p=4)
        ↓
3. derive_master_key("MiPassword2024!", params)
   ├─> _normalize_password("MiPassword2024!")
   │   • NFKC normalization
   │   • secret = b"MiPassword2024!"
   ├─> Argon2id(secret, sal, t=3, m=64MB, p=4)
   │   • Procesa 64 MB de memoria
   │   • 3 iteraciones temporales
   │   • Usa 4 hilos CPU
   └─> master_key = 0x4b2c8d1a... (32 bytes)
        ↓
4. derive_subkeys(master_key, b"key-encryption-key")
   ├─> HKDF-SHA256(master_key, info="gestor-seguro/v1/key-encryption-key")
   │   • Genera 64 bytes de material
   └─> kek_enc = okm[:32], kek_mac = okm[32:]
        ↓
5. Guardar en vault.json:
   {
     "kdf": {
       "algorithm": "argon2id",
       "salt": "mn45Op6Q..." (base64),
       "time_cost": 3,
       "memory_cost": 65536,
       "parallelism": 4
     }
   }
```

---

## 📊 VALIDACIÓN DE LÍMITES

**Tabla de validación:**

| Parámetro | Valor proyecto | Mínimo aceptado | Estándar |
|-----------|----------------|-----------------|----------|
| **Sal** | 128 bits | 128 bits | NIST SP 800-132 |
| **Argon2: t** | 3 | 1 | RFC 9106 |
| **Argon2: m** | 64 MB | 8 MB | RFC 9106 opción 2 |
| **Argon2: p** | 4 | 1 | RFC 9106 |
| **PBKDF2: iter** | 600,000 | 100,000 | OWASP 2023+ |

**Código de validación:**
```python
MIN_ARGON2 = {"time_cost": 1, "memory_cost": 8 * 1024, "parallelism": 1}
MIN_PBKDF2_ITERATIONS = 100_000

if getattr(params, "time_cost") < MIN_ARGON2["time_cost"]:
    raise WeakParametersError("time_cost demasiado bajo")
```

**Por qué validar al abrir:**
- Prevenir ataques de degradación de parámetros
- Si atacante modifica `vault.json` para bajar iteraciones → falla

---

## 💡 PREGUNTAS Y RESPUESTAS

### P1: ¿Por qué no usar solo SHA-256 para la contraseña?

**R:** SHA-256 es **demasiado rápido**:
```
SHA-256: ~1,000,000 hashes/segundo (GPU moderna)
Argon2id: ~5 hashes/segundo

Ataque de fuerza bruta:
• Con SHA-256: 1M contraseñas en 1 segundo
• Con Argon2id: 1M contraseñas en 55 horas
```

**Argon2id hace ataques 200,000× más costosos.**

---

### P2: ¿La sal es secreta?

**R:** **NO, la sal es PÚBLICA.**
- Se guarda en `vault.json` sin cifrar
- Propósito: prevenir rainbow tables, NO secreto
- Secreto es la **contraseña**, no la sal

**Analogía:** La sal es como una "variación pública" que hace cada contraseña única.

---

### P3: ¿Cuánto tiempo tomaría romper una contraseña?

**R:** Depende de la contraseña:

**Contraseña débil:** "password123"
```
Con Argon2id (200ms/intento):
• 10M contraseñas comunes × 0.2s = 23 días (1 CPU)
• Con 100 CPUs: ~6 horas
```

**Contraseña fuerte:** 12 caracteres aleatorios
```
95^12 = 540 trillones de combinaciones
Con 1,000 CPUs: ~34,000 años
```

---

### P4: ¿Por qué HKDF y no derivar directamente?

**R:** **Separación de dominio y mejores prácticas:**
- HKDF es estándar RFC 5869 diseñado específicamente para esto
- Usa `info` parameter para separar dominios
- Garantiza que `kek_enc` y `kek_mac` sean independientes

**Malo (no hacer):**
```python
kek_enc = master_key  # ❌ Reutilizar clave
kek_mac = master_key  # ❌ Reutilizar clave
```

**Bueno (correcto):**
```python
kek_enc, kek_mac = derive_subkeys(master_key, purpose)  # ✅
```

---

### P5: ¿Por qué 600,000 iteraciones en PBKDF2?

**R:** **Estándar OWASP 2023+:**
- En 2000: 1,000 iteraciones
- En 2010: 10,000 iteraciones
- En 2017: 100,000 iteraciones
- **En 2023: 600,000 iteraciones**

**Por qué aumentar:** Hardware cada vez más rápido → más iteraciones para mantener seguridad.

---

## 🧪 DEMOSTRACIÓN PRÁCTICA

### Script de prueba: `demo_kdf.py`

```python
from gestor.kdf import generate_salt, KdfParams, derive_master_key, derive_subkeys

# 1. Generar sal
print("1. GENERAR SAL")
sal = generate_salt()
print(f"Sal: {sal.hex()[:40]}... ({len(sal)} bytes)")

# 2. Crear parámetros
print("\n2. PARÁMETROS KDF")
params = KdfParams.new("argon2id")
print(f"Algoritmo: {params.algorithm}")
print(f"Sal: {params.salt.hex()[:40]}...")
print(f"time_cost: {params.time_cost}")
print(f"memory_cost: {params.memory_cost} KiB")
print(f"parallelism: {params.parallelism}")

# 3. Derivar clave maestra
print("\n3. DERIVAR CLAVE MAESTRA")
import time
inicio = time.time()
master = derive_master_key("MiPasswordSegura2024!", params)
fin = time.time()
print(f"Clave maestra: {master.hex()[:40]}... ({len(master)} bytes)")
print(f"Tiempo: {(fin-inicio)*1000:.0f}ms")

# 4. Derivar subclaves
print("\n4. DERIVAR SUBCLAVES (HKDF)")
enc_key, mac_key = derive_subkeys(master, b"key-encryption-key")
print(f"KEK_enc: {enc_key.hex()[:40]}... ({len(enc_key)} bytes)")
print(f"KEK_mac: {mac_key.hex()[:40]}... ({len(mac_key)} bytes)")
print(f"¿Son diferentes? {enc_key != mac_key}")

# 5. Validar que misma contraseña + sal = misma clave
print("\n5. DETERMINISMO")
master2 = derive_master_key("MiPasswordSegura2024!", params)
print(f"¿Mismo resultado? {master == master2}")

# 6. Validar que diferente sal = diferente clave
print("\n6. EFECTO DE LA SAL")
params2 = KdfParams.new("argon2id")
master3 = derive_master_key("MiPasswordSegura2024!", params2)
print(f"¿Diferente con otra sal? {master != master3}")
```

---

## 📚 ESTRUCTURA DE ARCHIVOS

```
gestor/
├── kdf.py                 ← ESTE MÓDULO (111 líneas)
│   ├── generate_salt()         # Genera sal segura
│   ├── KdfParams               # Clase parámetros
│   │   ├── new()              # Factory con sal nueva
│   │   ├── validate()         # Verificar seguridad
│   │   ├── to_dict()          # Serializar
│   │   └── from_dict()        # Deserializar
│   ├── _normalize_password()   # NFKC Unicode
│   ├── derive_master_key()     # Argon2id/PBKDF2
│   └── derive_subkeys()        # HKDF separación
│
└── vault.py               ← Usa kdf.py
    ├── Vault.create()     → llama KdfParams.new()
    ├── Vault.open()       → llama derive_master_key()
    └── _wrap_dek()        → llama derive_subkeys()
```

---

## ✅ CHECKLIST DE DEFENSA

### Preparación
- [ ] Ejecutar `python demo_defensa.py` (sección 1)
- [ ] Tener abierto `gestor/kdf.py` en editor
- [ ] Tener abierto `vault.json` para mostrar sal guardada

### Explicar
- [ ] Por qué Argon2id (memory-hard, resistente GPU)
- [ ] Por qué sal aleatoria (prevenir rainbow tables)
- [ ] Por qué NFKC (compatibilidad Unicode)
- [ ] Por qué HKDF (separar claves AES y HMAC)
- [ ] Por qué validar límites (prevenir degradación)

### Demostrar
- [ ] Mostrar generación de sal
- [ ] Mostrar derivación de clave (medir tiempo)
- [ ] Mostrar separación con HKDF
- [ ] Mostrar que misma contraseña+sal = misma clave
- [ ] Mostrar que diferente sal = diferente clave

---

## 🎓 CONCLUSIÓN

**Implementé derivación de claves segura con:**

✅ **Argon2id:** Memory-hard, resistente a GPU/ASIC, OWASP 2023+
✅ **PBKDF2-SHA256:** Alternativa compatible FIPS
✅ **Sal 128 bits:** Previene rainbow tables, única por bóveda
✅ **NFKC:** Normalización Unicode para consistencia
✅ **HKDF:** Separación de claves (AES ≠ HMAC)
✅ **Validación:** Límites mínimos para prevenir degradación

**Resultado:** Derivación segura que hace ataques de fuerza bruta computacionalmente imposibles (~200ms por intento).

---

**Archivo:** `gestor/kdf.py`  
**Líneas:** 111  
**Clases:** 1 (`KdfParams`)  
**Funciones:** 4 (generate_salt, _normalize_password, derive_master_key, derive_subkeys)  
**Estándares:** NIST SP 800-132, RFC 9106, RFC 5869, OWASP 2023+
