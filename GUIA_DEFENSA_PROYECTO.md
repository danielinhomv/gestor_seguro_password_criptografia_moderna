# 🎓 GUÍA DE DEFENSA DEL PROYECTO
## Gestor Seguro de Contraseñas - KDF y Almacenamiento Cero-Conocimiento

---

# 📋 ÍNDICE

1. [Resumen Ejecutivo](#resumen-ejecutivo)
2. [Arquitectura General](#arquitectura-general)
3. [Clases y Métodos Principales](#clases-y-métodos-principales)
4. [Flujo de Ejecución Completo](#flujo-de-ejecución-completo)
5. [Decisiones Criptográficas](#decisiones-criptográficas)
6. [Preguntas y Respuestas](#preguntas-y-respuestas)
7. [Demostración Práctica](#demostración-práctica)

---

# 1. RESUMEN EJECUTIVO

## ¿Qué es este proyecto?

Un **gestor de contraseñas** que implementa criptografía moderna para almacenar contraseñas de forma segura usando:

- **KDF adaptativas:** Argon2id y PBKDF2-HMAC-SHA256
- **Sal aleatoria:** 128 bits únicos por bóveda
- **Cifrado:** AES-256-CBC con IV aleatorio
- **Autenticación:** HMAC-SHA256 en modo Encrypt-then-MAC
- **Arquitectura:** Envelope Encryption (KEK → DEK → Datos)
- **Almacenamiento:** Conocimiento cero (backend solo ve bytes cifrados)

## ¿Por qué es importante?

Demuestra conceptos criptográficos clave aplicados a un caso de uso real:
- Protección de datos sensibles
- Derivación segura de claves
- Verificación de integridad
- Arquitectura escalable y segura

---

# 2. ARQUITECTURA GENERAL

## Capas del Sistema

```
┌─────────────────────────────────────────────────────────┐
│                   INTERFACES (CLI/GUI)                   │
│              cli.py              │        gui.py         │
└───────────────────┬──────────────┴───────────────────────┘
                    │
┌───────────────────▼──────────────────────────────────────┐
│                  CAPA DE LÓGICA (Vault)                  │
│                      vault.py                            │
│  • Gestión de bóveda                                     │
│  • Envelope encryption                                   │
│  • CRUD de entradas                                      │
└──────┬──────────────┬────────────────┬──────────────────┘
       │              │                │
┌──────▼──────┐  ┌───▼─────┐  ┌──────▼──────────┐
│    KDF      │  │ CIPHER  │  │    STORAGE      │
│   kdf.py    │  │cipher.py│  │   storage.py    │
├─────────────┤  ├─────────┤  ├─────────────────┤
│ • Argon2id  │  │ • AES   │  │ • FileStorage   │
│ • PBKDF2    │  │ • HMAC  │  │ • MemoryStorage │
│ • HKDF      │  │ • EtM   │  │ (extensible)    │
└─────────────┘  └─────────┘  └─────────────────┘
       │              │                │
       └──────────────┴────────────────┘
                      │
           ┌──────────▼──────────┐
           │      ERRORS         │
           │     errors.py       │
           └─────────────────────┘
```

## Módulos y Responsabilidades

| Módulo | Archivo | Responsabilidad |
|--------|---------|-----------------|
| **Errors** | `errors.py` | Excepciones personalizadas |
| **KDF** | `kdf.py` | Derivación de claves |
| **Cipher** | `cipher.py` | Cifrado y autenticación |
| **Storage** | `storage.py` | Persistencia de datos |
| **Vault** | `vault.py` | Orquestación y lógica principal |
| **CLI** | `cli.py` | Interfaz de línea de comandos |
| **GUI** | `gui.py` | Interfaz gráfica |

---

# 3. CLASES Y MÉTODOS PRINCIPALES

## 3.1. Módulo: `errors.py`

### Propósito
Definir excepciones específicas del dominio con mensajes genéricos para no revelar información a atacantes.

### Clases

```python
class GestorError(Exception):
    """Error base del gestor"""
    # Clase padre de todas las excepciones

class IntegrityError(GestorError):
    """HMAC no coincide: datos manipulados o clave incorrecta"""
    # Se lanza cuando falla la verificación HMAC

class InvalidPasswordError(GestorError):
    """Contraseña maestra incorrecta"""
    # Se lanza cuando no se puede descifrar la DEK

class VaultFormatError(GestorError):
    """Formato de bóveda inválido"""
    # Se lanza cuando vault.json está corrupto

class WeakParametersError(GestorError):
    """Parámetros KDF por debajo del mínimo"""
    # Se lanza si los parámetros son inseguros

class EntryNotFoundError(GestorError, KeyError):
    """Entrada no existe"""
    # Se lanza cuando se busca una entrada que no existe
```

### Por qué mensajes genéricos

**Malo:**
```python
raise InvalidPasswordError("HMAC no coincide en posición 32")
# ❌ Da información al atacante
```

**Bueno:**
```python
raise InvalidPasswordError("Contraseña maestra incorrecta o bóveda manipulada")
# ✅ Genérico, no revela detalles internos
```

---

## 3.2. Módulo: `kdf.py` (Key Derivation Functions)

### Propósito
Convertir contraseñas débiles en claves criptográficas fuertes de 256 bits.

### Constantes

```python
SALT_LEN = 16                    # 128 bits
KEY_LEN = 32                     # 256 bits
ARGON2ID = "argon2id"
PBKDF2_SHA256 = "pbkdf2-sha256"

# Valores por defecto (OWASP 2023+)
DEFAULT_ARGON2 = {
    "time_cost": 3,              # Iteraciones
    "memory_cost": 64 * 1024,    # 64 MB
    "parallelism": 4             # 4 hilos
}
DEFAULT_PBKDF2_ITERATIONS = 600_000
```

### Clase: `KdfParams`

```python
@dataclass(frozen=True)
class KdfParams:
    """Parámetros públicos de la KDF (no son secretos)"""
    
    algorithm: str               # "argon2id" o "pbkdf2-sha256"
    salt: bytes                  # 16 bytes aleatorios
    time_cost: int              # Solo para Argon2
    memory_cost: int            # Solo para Argon2
    parallelism: int            # Solo para Argon2
    iterations: int             # Solo para PBKDF2
```

#### Métodos de `KdfParams`:

**1. `new(algorithm, **overrides) -> KdfParams`**
```python
@classmethod
def new(cls, algorithm: str = ARGON2ID, **overrides) -> "KdfParams":
    """Crea parámetros nuevos con sal recién generada"""
    # 1. Genera sal aleatoria con secrets.token_bytes(16)
    # 2. Aplica valores por defecto según algoritmo
    # 3. Permite override de parámetros
    # 4. Valida que sean seguros
    return params
```

**Uso:**
```python
# Argon2id con valores por defecto
params = KdfParams.new()

# PBKDF2 con más iteraciones
params = KdfParams.new("pbkdf2-sha256", iterations=1_000_000)
```

**2. `validate() -> None`**
```python
def validate(self) -> None:
    """Verifica que los parámetros cumplen mínimos de seguridad"""
    # 1. Verifica longitud de sal >= 16 bytes
    # 2. Para Argon2: valida time_cost, memory_cost, parallelism
    # 3. Para PBKDF2: valida iterations >= 100,000
    # 4. Lanza WeakParametersError si falla
```

**Por qué validar:**
- Evita parámetros débiles que faciliten ataques
- Garantiza cumplimiento de estándares (NIST, OWASP)

**3. `to_dict() -> dict` y `from_dict(d) -> KdfParams`**
```python
def to_dict(self) -> dict:
    """Serializa a diccionario para guardar en JSON"""
    return {
        "algorithm": self.algorithm,
        "salt": base64.b64encode(self.salt).decode("ascii"),
        "time_cost": self.time_cost,  # etc.
    }

@classmethod
def from_dict(cls, d: dict) -> "KdfParams":
    """Deserializa desde JSON"""
    # 1. Lee y decodifica base64 de sal
    # 2. Convierte valores a tipos correctos
    # 3. Crea instancia de KdfParams
    # 4. Valida automáticamente
    return params
```

### Funciones principales

**1. `generate_salt(length=16) -> bytes`**
```python
def generate_salt(length: int = SALT_LEN) -> bytes:
    """Genera sal criptográficamente segura"""
    return secrets.token_bytes(length)
    # secrets usa CSPRNG del sistema operativo
```

**Por qué `secrets` y no `random`:**
- `random`: pseudoaleatorio, predecible → ❌ INSEGURO
- `secrets`: criptográficamente seguro → ✅ SEGURO

**2. `derive_master_key(password, params) -> bytes`**
```python
def derive_master_key(password: str, params: KdfParams) -> bytes:
    """Deriva clave maestra de 256 bits desde contraseña"""
    
    # 1. Normalizar contraseña (NFKC Unicode)
    secret = _normalize_password(password)
    
    # 2. Validar parámetros
    params.validate()
    
    # 3. Aplicar KDF según algoritmo
    if params.algorithm == ARGON2ID:
        return hash_secret_raw(
            secret=secret,
            salt=params.salt,
            time_cost=params.time_cost,
            memory_cost=params.memory_cost,
            parallelism=params.parallelism,
            hash_len=KEY_LEN,
            type=Type.ID
        )
    else:  # PBKDF2
        return hashlib.pbkdf2_hmac(
            "sha256",
            secret,
            params.salt,
            params.iterations,
            dklen=KEY_LEN
        )
```

**Flujo visual:**
```
"MiPassword123" → NFKC → b"MiPassword123"
                           +
                   sal (16 bytes)
                           ↓
                      Argon2id
              (3 iter × 64 MB × 4 hilos)
                           ↓
              clave_maestra (32 bytes)
```

**3. `derive_subkeys(master_key, purpose) -> (bytes, bytes)`**
```python
def derive_subkeys(master_key: bytes, purpose: bytes) -> tuple[bytes, bytes]:
    """HKDF: separa clave maestra en (enc_key, mac_key)"""
    
    okm = HKDF(
        algorithm=hashes.SHA256(),
        length=2 * KEY_LEN,          # 64 bytes
        salt=None,
        info=HKDF_INFO_PREFIX + purpose
    ).derive(master_key)
    
    return okm[:32], okm[32:]        # Enc key, MAC key
```

**Por qué separar claves:**
- NUNCA usar misma clave para cifrar y autenticar
- Separación de dominio: claves para fines distintos
- HKDF es una KDF basada en HMAC diseñada para esto

**Ejemplo:**
```python
master = derive_master_key("pass123", params)
# master = a1b2c3d4... (32 bytes)

enc_key, mac_key = derive_subkeys(master, b"KEK")
# enc_key = e5f6g7h8... (32 bytes)
# mac_key = i9j0k1l2... (32 bytes)
```

---

## 3.3. Módulo: `cipher.py` (Cifrado y Autenticación)

### Propósito
Implementar cifrado AES-256-CBC + HMAC-SHA256 en modo Encrypt-then-MAC.

### Constantes

```python
FORMAT_VERSION = b"\x01"
IV_LEN = 16                      # 128 bits para AES
TAG_LEN = 32                     # 256 bits para HMAC-SHA256
BLOCK_BITS = 128                 # Tamaño de bloque AES
KEY_LEN = 32                     # 256 bits
MIN_BLOB_LEN = 1 + 16 + 16 + 32  # versión + IV + 1 bloque + HMAC
```

### Formato del Blob Cifrado

```
┌─────────┬────────┬─────────────────────┬──────────┐
│ Versión │   IV   │     Ciphertext      │   HMAC   │
│  (1 B)  │ (16 B) │  (múltiplo de 16)   │  (32 B)  │
└─────────┴────────┴─────────────────────┴──────────┘
     │        │              │                 │
     │        │              │                 └─ Autenticación
     │        │              └─ Datos cifrados con padding PKCS#7
     │        └─ Aleatorio por cada cifrado
     └─ Versión del formato (permite evolución)
```

### Funciones principales

**1. `compute_hmac(mac_key, version, iv, ciphertext, associated_data) -> bytes`**
```python
def compute_hmac(mac_key: bytes, version: bytes, iv: bytes,
                 ciphertext: bytes, associated_data: bytes = b"") -> bytes:
    """Calcula HMAC-SHA256 sobre todos los componentes"""
    
    mac = hmac.new(mac_key, digestmod=hashlib.sha256)
    mac.update(version)
    mac.update(len(associated_data).to_bytes(8, "big"))  # Prefijo de longitud
    mac.update(associated_data)
    mac.update(iv)
    mac.update(ciphertext)
    return mac.digest()  # 32 bytes
```

**Por qué incluir longitud de AD:**
- Evita ambigüedad de concatenación
- `AD1="ab", AD2="cd"` vs `AD1="abc", AD2="d"` son distintos

**2. `verify_hmac(mac_key, version, iv, ciphertext, tag, associated_data) -> None`**
```python
def verify_hmac(mac_key: bytes, version: bytes, iv: bytes,
                ciphertext: bytes, tag: bytes, associated_data: bytes = b"") -> None:
    """Verifica HMAC en tiempo constante"""
    
    expected = compute_hmac(mac_key, version, iv, ciphertext, associated_data)
    
    if not hmac.compare_digest(expected, tag):
        raise IntegrityError("Fallo de autenticación de los datos cifrados")
```

**Por qué `compare_digest`:**
- Comparación en tiempo constante
- Evita timing attacks
- `expected == tag` sería vulnerable (se detiene en primer bit diferente)

**3. `encrypt(enc_key, mac_key, plaintext, associated_data) -> bytes`**
```python
def encrypt(enc_key: bytes, mac_key: bytes, plaintext: bytes,
            associated_data: bytes = b"") -> bytes:
    """Cifra con AES-256-CBC y añade HMAC (Encrypt-then-MAC)"""
    
    # 1. Verificar claves
    _check_keys(enc_key, mac_key)
    
    # 2. Generar IV aleatorio
    iv = secrets.token_bytes(IV_LEN)  # 16 bytes
    
    # 3. Añadir padding PKCS#7
    padder = padding.PKCS7(BLOCK_BITS).padder()
    padded = padder.update(plaintext) + padder.finalize()
    
    # 4. Cifrar con AES-256-CBC
    encryptor = Cipher(algorithms.AES(enc_key), modes.CBC(iv)).encryptor()
    ciphertext = encryptor.update(padded) + encryptor.finalize()
    
    # 5. Calcular HMAC sobre todo
    tag = compute_hmac(mac_key, FORMAT_VERSION, iv, ciphertext, associated_data)
    
    # 6. Ensamblar blob
    return FORMAT_VERSION + iv + ciphertext + tag
```

**Flujo visual:**
```
plaintext: "password123"
    ↓ PKCS#7 padding
padded: "password123\x05\x05\x05\x05\x05"
    ↓ AES-256-CBC(enc_key, iv)
ciphertext: 0x4a7f2e...
    ↓ HMAC-SHA256(mac_key, version|AD|iv|ciphertext)
tag: 0x9b3c1a...
    ↓ Ensamblar
blob: [0x01][IV 16B][ciphertext][tag 32B]
```

**4. `decrypt(enc_key, mac_key, blob, associated_data) -> bytes`**
```python
def decrypt(enc_key: bytes, mac_key: bytes, blob: bytes,
            associated_data: bytes = b"") -> bytes:
    """Verifica HMAC primero, luego descifra"""
    
    # 1. Verificar claves
    _check_keys(enc_key, mac_key)
    
    # 2. Verificar longitud mínima
    if len(blob) < MIN_BLOB_LEN or ...:
        raise IntegrityError("Fallo de autenticación")
    
    # 3. Extraer componentes
    version = blob[:1]
    iv = blob[1:1+IV_LEN]
    ciphertext = blob[1+IV_LEN:-TAG_LEN]
    tag = blob[-TAG_LEN:]
    
    # 4. ⚠️ VERIFICAR HMAC PRIMERO (Encrypt-then-MAC)
    verify_hmac(mac_key, version, iv, ciphertext, tag, associated_data)
    
    # 5. Verificar versión
    if version != FORMAT_VERSION:
        raise IntegrityError("Versión no soportada")
    
    # 6. Descifrar (solo si HMAC válido)
    decryptor = Cipher(algorithms.AES(enc_key), modes.CBC(iv)).decryptor()
    padded = decryptor.update(ciphertext) + decryptor.finalize()
    
    # 7. Quitar padding
    unpadder = padding.PKCS7(BLOCK_BITS).unpadder()
    return unpadder.update(padded) + unpadder.finalize()
```

**Orden crítico: Encrypt-then-MAC**

```
CIFRADO:
1. Cifrar plaintext → ciphertext
2. HMAC(ciphertext) → tag
3. Enviar: ciphertext + tag

DESCIFRADO:
1. ✅ Verificar HMAC primero
2. Si HMAC inválido → ERROR, no descifrar
3. Si HMAC válido → descifrar
```

**Por qué este orden evita padding oracle:**
- Atacante no puede saber si el padding es válido
- Cualquier modificación → mismo error genérico
- No hay "oráculo" que responda si el padding es correcto

---

## 3.4. Módulo: `storage.py` (Almacenamiento)

### Propósito
Abstraer la persistencia de datos. Backend "tonto" que solo guarda/lee bytes cifrados.

### Clase Base: `StorageBackend` (Abstracta)

```python
class StorageBackend(ABC):
    """Interfaz que todos los backends deben implementar"""
    
    @abstractmethod
    def exists(self) -> bool:
        """¿Existe la bóveda?"""
        pass
    
    @abstractmethod
    def read(self) -> bytes:
        """Lee bytes del almacenamiento"""
        pass
    
    @abstractmethod
    def write(self, data: bytes) -> None:
        """Escribe bytes al almacenamiento"""
        pass
```

### Implementación: `FileStorage`

```python
class FileStorage(StorageBackend):
    """Archivo local con escritura atómica"""
    
    def __init__(self, path: str | os.PathLike):
        self.path = Path(path)
    
    def exists(self) -> bool:
        return self.path.exists()
    
    def read(self) -> bytes:
        return self.path.read_bytes()
    
    def write(self, data: bytes) -> None:
        # 1. Crear directorio padre si no existe
        self.path.parent.mkdir(parents=True, exist_ok=True)
        
        # 2. Escribir a archivo temporal
        tmp = self.path.with_name(self.path.name + ".tmp")
        with open(tmp, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())  # Forzar escritura al disco
        
        # 3. Reemplazar atómicamente (nunca queda a medio escribir)
        os.replace(tmp, self.path)
```

**Por qué escritura atómica:**
- Si se corta la luz durante escritura: o tienes archivo completo viejo o completo nuevo
- NUNCA un archivo a medio escribir (corrupto)
- `os.replace()` es atómico en todos los OS modernos

### Implementación: `MemoryStorage`

```python
class MemoryStorage(StorageBackend):
    """Backend en RAM (para tests)"""
    
    def __init__(self):
        self.data: bytes | None = None
    
    def exists(self) -> bool:
        return self.data is not None
    
    def read(self) -> bytes:
        if self.data is None:
            raise FileNotFoundError("Bóveda vacía")
        return self.data
    
    def write(self, data: bytes) -> None:
        self.data = bytes(data)  # Copia defensiva
```

**Por qué útil:**
- Tests rápidos sin tocar disco
- Simular servidor remoto sin implementar networking

### Principio de Conocimiento Cero

```python
# El storage solo ve BYTES CIFRADOS:
storage.write(b"\x01\x4a\x7f\x2e...")  # No sabe qué es esto

# Para el storage, podría ser:
# - Una imagen
# - Un video
# - Contraseñas
# - Cualquier cosa
# → NO PUEDE APRENDER NADA (conocimiento cero)
```

---

## 3.5. Módulo: `vault.py` (Bóveda - Orquestación)

### Propósito
Gestionar la bóveda de contraseñas usando envelope encryption.

### Arquitectura de Claves (Envelope Encryption)

```
Contraseña Maestra
        ↓ KDF(sal)
   Clave Maestra (solo RAM)
        ↓ HKDF
   KEK (Key Encryption Key)
        ↓ envuelve con AES+HMAC
   DEK (Data Encryption Key) ← Aleatoria, 64 bytes
        ↓ cifra con AES+HMAC
   Entrada 1, Entrada 2, ... Entrada N
```

**Beneficio:** Cambiar contraseña maestra = solo re-envolver DEK (rápido)

### Clase: `Vault`

#### Atributos privados

```python
class Vault:
    _storage: StorageBackend         # Backend de persistencia
    _vault_id: str                   # UUID único de la bóveda
    _params: KdfParams               # Parámetros KDF (incluye sal)
    _wrapped_dek: bytes              # DEK cifrada
    _enc_key: bytes | None           # DEK[:32] (AES)
    _mac_key: bytes | None           # DEK[32:] (HMAC)
    _entries: dict[str, str]         # entry_id → blob_base64
```

#### Métodos estáticos de factory

**1. `Vault.create(storage, master_password, kdf_algorithm, overwrite, **kdf_overrides)`**

```python
@classmethod
def create(cls, storage: StorageBackend, master_password: str,
           kdf_algorithm: str = ARGON2ID, overwrite: bool = False,
           **kdf_overrides) -> "Vault":
    """Crea una nueva bóveda"""
    
    # 1. Verificar que no existe (a menos que overwrite=True)
    if storage.exists() and not overwrite:
        raise FileExistsError("Ya existe una bóveda")
    
    # 2. Generar parámetros KDF (incluye sal nueva)
    params = KdfParams.new(kdf_algorithm, **kdf_overrides)
    
    # 3. Generar vault_id único
    vault_id = str(uuid.uuid4())
    
    # 4. Generar DEK aleatoria (64 bytes = 32 AES + 32 HMAC)
    dek = secrets.token_bytes(DEK_LEN)
    
    # 5. Envolver DEK con KEK derivada de contraseña maestra
    wrapped = _wrap_dek(master_password, params, vault_id, dek)
    
    # 6. Crear instancia de Vault
    vault = cls(storage, vault_id, params, wrapped, dek, {})
    
    # 7. Guardar en disco
    vault.save()
    
    return vault
```

**Flujo visual:**
```
"MiPassword123"
    ↓ KDF(sal nueva)
Clave Maestra
    ↓ HKDF
KEK_enc + KEK_mac
    ↓ envuelve
DEK_aleatoria (secrets.token_bytes(64))
    ↓ AES-CBC + HMAC
wrapped_dek (blob cifrado)
    ↓ guardar
vault.json: {
    "vault_id": "uuid...",
    "kdf": {"salt": "...", ...},
    "wrapped_key": "base64(wrapped_dek)",
    "entries": {}
}
```

**2. `Vault.open(storage, master_password)`**

```python
@classmethod
def open(cls, storage: StorageBackend, master_password: str) -> "Vault":
    """Abre bóveda existente"""
    
    # 1. Leer y parsear JSON del disco
    data = json.loads(storage.read().decode("utf-8"))
    
    # 2. Verificar formato y versión
    if data.get("format") != VAULT_FORMAT or data.get("version") != VAULT_VERSION:
        raise VaultFormatError("Formato no soportado")
    
    # 3. Extraer componentes
    vault_id = str(uuid.UUID(data["vault_id"]))
    params = KdfParams.from_dict(data["kdf"])
    wrapped = base64.b64decode(data["wrapped_key"])
    entries = dict(data["entries"])
    
    # 4. Desenvolver DEK (aquí se usa la contraseña maestra)
    dek = _unwrap_dek(master_password, params, vault_id, wrapped)
    # Si contraseña incorrecta → InvalidPasswordError
    
    # 5. Crear instancia con DEK en RAM
    return cls(storage, vault_id, params, wrapped, dek, entries)
```

**Flujo visual:**
```
Usuario: "MiPassword123"
    ↓ leer vault.json
sal guardada + params
    ↓ KDF(contraseña, sal)
Clave Maestra
    ↓ HKDF
KEK_enc + KEK_mac
    ↓ descifrar wrapped_dek
Verificar HMAC ✓
    ↓ si OK
DEK queda en RAM (self._enc_key, self._mac_key)
    ↓ si FALLA
raise InvalidPasswordError
```

#### Métodos de gestión de entradas

**3. `add_entry(site, username, password, notes) -> str`**

```python
def add_entry(self, site: str, username: str, password: str, notes: str = "") -> str:
    """Añade entrada cifrada a la bóveda"""
    
    self._require_unlocked()  # Verificar que DEK esté en RAM
    
    # 1. Generar ID único
    entry_id = str(uuid.uuid4())
    
    # 2. Timestamp
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    
    # 3. Crear diccionario de entrada
    entry_data = {
        "site": site,
        "username": username,
        "password": password,
        "notes": notes,
        "created": now,
        "updated": now
    }
    
    # 4. Cifrar y guardar
    self._store(entry_id, entry_data)
    
    return entry_id
```

**4. `get_entry(entry_id) -> dict`**

```python
def get_entry(self, entry_id: str) -> dict:
    """Recupera y descifra entrada"""
    
    self._require_unlocked()
    
    # 1. Verificar que existe
    if entry_id not in self._entries:
        raise EntryNotFoundError(entry_id)
    
    # 2. Obtener blob cifrado (base64)
    blob = base64.b64decode(self._entries[entry_id])
    
    # 3. Descifrar con DEK y AD específico
    plaintext = cipher.decrypt(
        self._enc_key,
        self._mac_key,
        blob,
        _entry_ad(self._vault_id, entry_id)
    )
    
    # 4. Parsear JSON
    entry = json.loads(plaintext.decode("utf-8"))
    entry["id"] = entry_id
    
    return entry
```

**5. `update_entry(entry_id, **changes) -> None`**

```python
def update_entry(self, entry_id: str, **changes) -> None:
    """Actualiza campos de una entrada"""
    
    # 1. Obtener entrada actual
    entry = self.get_entry(entry_id)
    entry.pop("id")
    
    # 2. Validar campos permitidos
    allowed = {"site", "username", "password", "notes"}
    unknown = set(changes) - allowed
    if unknown:
        raise ValueError(f"Campos no permitidos: {sorted(unknown)}")
    
    # 3. Aplicar cambios y actualizar timestamp
    entry.update(changes, updated=datetime.now(timezone.utc).isoformat())
    
    # 4. Re-cifrar y guardar
    self._store(entry_id, entry)
```

**6. `delete_entry(entry_id) -> None`**

```python
def delete_entry(self, entry_id: str) -> None:
    """Elimina entrada"""
    
    self._require_unlocked()
    
    if self._entries.pop(entry_id, None) is None:
        raise EntryNotFoundError(entry_id)
    
    self.save()
```

**7. `list_entries() -> list[dict]`**

```python
def list_entries(self) -> list[dict]:
    """Lista entradas sin contraseñas (resumen)"""
    
    result = []
    for entry_id in self._entries:
        e = self.get_entry(entry_id)
        result.append({
            "id": entry_id,
            "site": e["site"],
            "username": e["username"]
        })
    return sorted(result, key=lambda e: (e["site"].lower(), e["username"].lower()))
```

**8. `find(site) -> list[dict]`**

```python
def find(self, site: str) -> list[dict]:
    """Busca entradas por sitio"""
    
    needle = site.lower()
    return [
        self.get_entry(e["id"])
        for e in self.list_entries()
        if needle in e["site"].lower()
    ]
```

#### Cambio de contraseña maestra

**9. `change_master_password(new_password) -> None`**

```python
def change_master_password(self, new_password: str) -> None:
    """Cambiar contraseña maestra sin re-cifrar entradas"""
    
    self._require_unlocked()
    
    # 1. Generar nuevos parámetros con NUEVA sal
    new_params = KdfParams.new(
        self._params.algorithm,
        **{k: getattr(self._params, k)
           for k in ("time_cost", "memory_cost", "parallelism", "iterations")}
    )
    
    # 2. Obtener DEK actual (que NO va a cambiar)
    dek = self._enc_key + self._mac_key
    
    # 3. Re-envolver DEK con nueva contraseña y nueva sal
    self._wrapped_dek = _wrap_dek(new_password, new_params, self._vault_id, dek)
    
    # 4. Actualizar parámetros y guardar
    self._params = new_params
    self.save()
    
    # ⚠️ NOTA: self._entries NO se toca (mismo ciphertext)
```

**Por qué es rápido:**
- Solo re-cifra 1 objeto (la DEK de 64 bytes)
- No importa si tienes 10 o 10,000 contraseñas
- Tiempo: ~0.2 segundos (constante)

#### Métodos internos auxiliares

**10. `_store(entry_id, entry_dict) -> None`**

```python
def _store(self, entry_id: str, entry: dict) -> None:
    """Cifra entrada y guarda en self._entries"""
    
    # 1. Serializar a JSON
    plaintext = json.dumps(entry, ensure_ascii=False).encode("utf-8")
    
    # 2. Cifrar con DEK y AD específico
    blob = cipher.encrypt(
        self._enc_key,
        self._mac_key,
        plaintext,
        _entry_ad(self._vault_id, entry_id)
    )
    
    # 3. Guardar como base64
    self._entries[entry_id] = base64.b64encode(blob).decode("ascii")
    
    # 4. Persistir en disco
    self.save()
```

**11. `_require_unlocked() -> None`**

```python
def _require_unlocked(self) -> None:
    """Verifica que la bóveda esté desbloqueada"""
    if self.locked:
        raise RuntimeError("La bóveda está bloqueada")
```

**12. `save() -> None`**

```python
def save(self) -> None:
    """Serializa y guarda en storage"""
    
    doc = {
        "format": VAULT_FORMAT,
        "version": VAULT_VERSION,
        "vault_id": self._vault_id,
        "kdf": self._params.to_dict(),
        "wrapped_key": base64.b64encode(self._wrapped_dek).decode("ascii"),
        "entries": self._entries
    }
    
    json_bytes = json.dumps(doc, indent=2, sort_keys=True).encode("utf-8")
    self._storage.write(json_bytes)
```

**13. `lock() -> None`**

```python
def lock(self) -> None:
    """Olvida las claves de RAM"""
    self._enc_key = None
    self._mac_key = None
    # Nota: Python no garantiza borrado de memoria
    # (bytes es inmutable, el GC decide cuándo liberar)
```

#### Context manager

```python
def __enter__(self) -> "Vault":
    return self

def __exit__(self, *exc) -> None:
    self.lock()
```

**Uso:**
```python
with Vault.open(storage, "password") as vault:
    vault.add_entry("github.com", "user", "pass")
# Al salir del with, vault.lock() se llama automáticamente
```

---

## 3.6. Funciones Auxiliares de `vault.py`

**`_header_ad(vault_id, params) -> bytes`**

```python
def _header_ad(vault_id: str, params: KdfParams) -> bytes:
    """Associated Data de la cabecera"""
    canonical = json.dumps(params.to_dict(), sort_keys=True, separators=(",", ":"))
    return f"{VAULT_FORMAT}|v{VAULT_VERSION}|{vault_id}|{canonical}".encode("utf-8")
```

**Por qué:**
- Autentica parámetros KDF
- Si atacante cambia `time_cost: 3` a `time_cost: 1`, falla HMAC
- Vincula wrapped_dek a cabecera específica

**`_entry_ad(vault_id, entry_id) -> bytes`**

```python
def _entry_ad(vault_id: str, entry_id: str) -> bytes:
    """Associated Data de cada entrada"""
    return f"entry|{vault_id}|{entry_id}".encode("utf-8")
```

**Por qué:**
- Vincula ciphertext a vault_id y entry_id específicos
- No puedes copiar ciphertext de entrada A a entrada B
- No puedes copiar ciphertext de bóveda 1 a bóveda 2

**`_wrap_dek(password, params, vault_id, dek) -> bytes`**

```python
def _wrap_dek(password: str, params: KdfParams, vault_id: str, dek: bytes) -> bytes:
    """Envuelve DEK con KEK derivada de contraseña"""
    
    # 1. Derivar KEK desde contraseña
    kek_enc, kek_mac = derive_subkeys(
        derive_master_key(password, params),
        KEK_PURPOSE
    )
    
    # 2. Cifrar DEK con KEK
    return cipher.encrypt(kek_enc, kek_mac, dek, _header_ad(vault_id, params))
```

**`_unwrap_dek(password, params, vault_id, wrapped) -> bytes`**

```python
def _unwrap_dek(password: str, params: KdfParams, vault_id: str, wrapped: bytes) -> bytes:
    """Desenvuelve DEK verificando contraseña"""
    
    # 1. Derivar KEK desde contraseña
    kek_enc, kek_mac = derive_subkeys(
        derive_master_key(password, params),
        KEK_PURPOSE
    )
    
    # 2. Descifrar DEK
    try:
        dek = cipher.decrypt(kek_enc, kek_mac, wrapped, _header_ad(vault_id, params))
    except IntegrityError:
        # Contraseña incorrecta y cabecera manipulada son indistinguibles
        raise InvalidPasswordError("Contraseña maestra incorrecta o bóveda manipulada")
    
    # 3. Validar longitud
    if len(dek) != DEK_LEN:
        raise VaultFormatError("Clave de bóveda inválida")
    
    return dek
```

---

# 4. FLUJO DE EJECUCIÓN COMPLETO

## 4.1. Crear Bóveda Nueva

```
Usuario ejecuta: python -m gestor.cli init
    ↓
1. cli.py: _ask_new_password() → "MiPassword2024!"
    ↓
2. vault.py: Vault.create(storage, "MiPassword2024!")
    ↓
3. kdf.py: KdfParams.new(ARGON2ID)
   • generate_salt() → sal = secrets.token_bytes(16)
   • params = KdfParams(algorithm="argon2id", salt=sal, t=3, m=64k, p=4)
    ↓
4. vault.py: vault_id = uuid.uuid4()
    ↓
5. vault.py: dek = secrets.token_bytes(64)
    ↓
6. vault.py: _wrap_dek("MiPassword2024!", params, vault_id, dek)
   ├─> kdf.py: derive_master_key("MiPassword2024!", params)
   │   • _normalize_password("MiPassword2024!") → b"MiPassword2024!"
   │   • Argon2id(b"MiPassword2024!", sal, t=3, m=64MB, p=4)
   │   • → master_key (32 bytes)
   ├─> kdf.py: derive_subkeys(master_key, b"key-encryption-key")
   │   • HKDF(master_key, info=b"gestor-seguro/v1/key-encryption-key")
   │   • → kek_enc (32 bytes), kek_mac (32 bytes)
   └─> cipher.py: encrypt(kek_enc, kek_mac, dek, AD=header)
       • iv = secrets.token_bytes(16)
       • ciphertext = AES-256-CBC(kek_enc, iv, dek)
       • hmac = HMAC-SHA256(kek_mac, version|AD|iv|ciphertext)
       • → wrapped_dek = version|iv|ciphertext|hmac
    ↓
7. vault.py: vault.save()
   • storage.py: FileStorage.write(json_bytes)
   • Escribe vault.json atómicamente
    ↓
8. cli.py: print("Bóveda creada en vault.json")
```

**Resultado en disco (`vault.json`):**
```json
{
  "format": "gestor-seguro-vault",
  "version": 1,
  "vault_id": "a1b2c3d4-...",
  "kdf": {
    "algorithm": "argon2id",
    "salt": "mXfOLp3Q...",
    "time_cost": 3,
    "memory_cost": 65536,
    "parallelism": 4
  },
  "wrapped_key": "AQH3k9m2pL...",
  "entries": {}
}
```

---

## 4.2. Añadir Contraseña

```
Usuario ejecuta: python -m gestor.cli add github.com usuario --generate 24
    ↓
1. cli.py: Vault.open(storage, contraseña_maestra)
   [Ver flujo 4.3 - Abrir Bóveda]
    ↓
2. cli.py: generate_password(24)
   • pwd = "".join(secrets.choice(alphabet) for _ in range(24))
   • → "Kx9#mP2@qL4$wR7^nT1!zY8%"
    ↓
3. vault.py: vault.add_entry("github.com", "usuario", "Kx9#...")
    ↓
4. vault.py: entry_id = uuid.uuid4() → "e5f6g7h8-..."
    ↓
5. vault.py: entry_data = {
       "site": "github.com",
       "username": "usuario",
       "password": "Kx9#mP2@qL4$wR7^nT1!zY8%",
       "notes": "",
       "created": "2024-11-24T10:30:00Z",
       "updated": "2024-11-24T10:30:00Z"
   }
    ↓
6. vault.py: _store(entry_id, entry_data)
   ├─> plaintext = json.dumps(entry_data).encode("utf-8")
   │   • plaintext = b'{"site":"github.com",...}'
   ├─> AD = _entry_ad(vault_id, entry_id)
   │   • AD = b"entry|a1b2c3d4...|e5f6g7h8..."
   └─> cipher.py: encrypt(dek[:32], dek[32:], plaintext, AD)
       • iv = secrets.token_bytes(16)
       • padded = plaintext + PKCS#7_padding
       • ciphertext = AES-256-CBC(dek_enc, iv, padded)
       • hmac = HMAC-SHA256(dek_mac, version|AD|iv|ciphertext)
       • blob = version|iv|ciphertext|hmac
       • → self._entries[entry_id] = base64(blob)
    ↓
7. vault.py: save()
   • storage.write(json_bytes)
    ↓
8. cli.py: print("Guardada (id e5f6...): Kx9#...")
```

**Resultado en disco (`vault.json`):**
```json
{
  ...
  "entries": {
    "e5f6g7h8-...": "AQxK7pL3mN..."
  }
}
```

---

## 4.3. Abrir Bóveda y Recuperar Contraseña

```
Usuario ejecuta: python -m gestor.cli get github
    ↓
1. cli.py: Vault.open(storage, contraseña_maestra)
    ↓
2. storage.py: data = FileStorage.read()
   • data = vault.json bytes
    ↓
3. vault.py: json.loads(data)
   • Parsea JSON
   • Extrae: vault_id, params, wrapped_key, entries
    ↓
4. vault.py: _unwrap_dek(contraseña_maestra, params, vault_id, wrapped_key)
   ├─> kdf.py: derive_master_key(contraseña_maestra, params)
   │   • Argon2id(contraseña_maestra, sal_guardada, t=3, m=64MB, p=4)
   │   • → master_key
   ├─> kdf.py: derive_subkeys(master_key, b"key-encryption-key")
   │   • HKDF(master_key)
   │   • → kek_enc, kek_mac
   └─> cipher.py: decrypt(kek_enc, kek_mac, wrapped_key, AD=header)
       • Extrae: version, iv, ciphertext, hmac
       • verify_hmac(kek_mac, version, iv, ciphertext, hmac, AD)
       │   ├─> Si HMAC incorrecto → raise IntegrityError
       │   │   → catch → raise InvalidPasswordError("Contraseña incorrecta")
       │   └─> Si HMAC OK: continuar
       • descifrar: AES-256-CBC.decrypt(kek_enc, iv, ciphertext)
       • quitar padding PKCS#7
       • → dek (64 bytes)
    ↓
5. vault.py: self._enc_key = dek[:32], self._mac_key = dek[32:]
   • DEK queda en RAM
    ↓
6. cli.py: vault.find("github")
    ↓
7. vault.py: list_entries()
   • Para cada entry_id en self._entries:
     • get_entry(entry_id) [ver paso 8]
     • Si "github" in entry["site"].lower(): añadir a resultados
    ↓
8. vault.py: get_entry(entry_id)
   ├─> blob = base64.decode(self._entries[entry_id])
   ├─> AD = _entry_ad(vault_id, entry_id)
   └─> cipher.py: decrypt(dek_enc, dek_mac, blob, AD)
       • verify_hmac(...) → Si falla, raise IntegrityError
       • descifrar AES-256-CBC
       • quitar padding
       • → plaintext = b'{"site":"github.com",...}'
    ↓
9. vault.py: entry = json.loads(plaintext)
   • entry = {"site": "github.com", "username": "usuario", "password": "Kx9#..."}
    ↓
10. cli.py: print(f"{entry['site']}  {entry['username']}  {entry['password']}")
    • Salida: github.com  usuario  Kx9#mP2@qL4$wR7^nT1!zY8%
```

---

## 4.4. Cambiar Contraseña Maestra

```
Usuario ejecuta: python -m gestor.cli passwd
    ↓
1. cli.py: Vault.open(storage, contraseña_antigua)
   [Ver flujo 4.3]
   • DEK queda en RAM
    ↓
2. cli.py: _ask_new_password() → "NuevaPassword2024!"
    ↓
3. vault.py: change_master_password("NuevaPassword2024!")
    ↓
4. vault.py: new_params = KdfParams.new(algoritmo_actual)
   • generate_salt() → nueva_sal (16 bytes, DIFERENTE)
   • new_params = KdfParams(..., salt=nueva_sal)
    ↓
5. vault.py: dek = self._enc_key + self._mac_key
   • dek = LA MISMA de siempre (no cambia)
    ↓
6. vault.py: _wrap_dek("NuevaPassword2024!", new_params, vault_id, dek)
   ├─> kdf.py: derive_master_key("NuevaPassword2024!", new_params)
   │   • Argon2id("NuevaPassword2024!", nueva_sal, ...)
   │   • → nueva_master_key
   ├─> kdf.py: derive_subkeys(nueva_master_key, b"key-encryption-key")
   │   • → nueva_kek_enc, nueva_kek_mac
   └─> cipher.py: encrypt(nueva_kek_enc, nueva_kek_mac, dek, AD=nueva_header)
       • iv = secrets.token_bytes(16) (nuevo IV)
       • ciphertext = AES-256-CBC(nueva_kek_enc, nuevo_iv, dek)
       • hmac = HMAC-SHA256(nueva_kek_mac, ...)
       • → nueva_wrapped_dek
    ↓
7. vault.py: self._wrapped_dek = nueva_wrapped_dek
8. vault.py: self._params = new_params
9. vault.py: save()
   • storage.write(json_bytes)
   • NOTA: self._entries NO cambia (mismo diccionario, mismos ciphertexts)
    ↓
10. cli.py: print("Contraseña maestra cambiada")
```

**Resultado en disco:**
```json
{
  ...
  "kdf": {
    "algorithm": "argon2id",
    "salt": "b4c8e1f7...",  ← NUEVA SAL
    ...
  },
  "wrapped_key": "AQJ5m3n8...",  ← NUEVA wrapped_dek
  "entries": {
    "e5f6g7h8-...": "AQxK7pL3mN..."  ← MISMO ciphertext (no cambió)
  }
}
```

**Tiempo:** ~0.2 segundos (constante, no depende del número de entradas)

---

# 5. DECISIONES CRIPTOGRÁFICAS

## 5.1. ¿Por qué Argon2id?

| Característica | Beneficio |
|----------------|-----------|
| **Memory-hard** | Requiere 64 MB de RAM → resistente a GPU/ASIC |
| **Time-hard** | Iteraciones configurables → ajustable según hardware |
| **Hybrid** | Argon2id = Argon2i (resistente a side-channel) + Argon2d (resistente a GPU) |
| **Estándar** | Winner Password Hashing Competition 2015 |
| **Recomendado** | OWASP, NIST SP 800-63B |

**Configuración elegida:**
```python
time_cost = 3          # Iteraciones (más = más lento)
memory_cost = 65536    # 64 MB (más = más difícil GPU)
parallelism = 4        # 4 hilos (aprovecha multi-core)
```

**Tiempo de derivación:** ~200ms (hace que probar 1 millón de contraseñas = 55 horas)

---

## 5.2. ¿Por qué PBKDF2 como alternativa?

| Característica | Beneficio |
|----------------|-----------|
| **Compatible FIPS** | Aprobado por NIST SP 800-132 |
| **Amplia adopción** | Implementado en todas las bibliotecas |
| **Sin dependencias** | Parte de stdlib de Python (hashlib) |

**Configuración elegida:**
```python
iterations = 600_000   # OWASP 2023: mínimo 600k
hash_function = SHA256
```

**Desventaja vs Argon2id:**
- No es memory-hard → más vulnerable a GPU

---

## 5.3. ¿Por qué sal aleatoria?

**Sin sal:**
```
Usuario A: "password123" → SHA256 → a1b2c3d4...
Usuario B: "password123" → SHA256 → a1b2c3d4... (igual!)
```
→ Atacante precalcula hashes de contraseñas comunes (rainbow tables)

**Con sal:**
```
Usuario A: "password123" + sal_A → Argon2id → e5f6g7h8...
Usuario B: "password123" + sal_B → Argon2id → i9j0k1l2... (diferente)
```
→ Rainbow tables no sirven, atacante debe probar cada usuario individualmente

**Sal de 128 bits:**
- 2^128 sales posibles = imposible precalcular todas

---

## 5.4. ¿Por qué AES-256-CBC?

| Decisión | Justificación |
|----------|---------------|
| **AES-256** | Estándar industria, aprobado por NSA para TOP SECRET |
| **CBC** | Modo clásico, bien entendido, IV aleatorio por operación |
| **IV aleatorio** | Esencial para seguridad de CBC, 128 bits |
| **PKCS#7 padding** | Estándar, permite bloques no múltiplos de 16 |

**Por qué no AES-GCM:**
- Requisito del proyecto especifica AES-CBC + HMAC
- En diseño nuevo, AES-GCM sería preferible (AEAD, más simple)

---

## 5.5. ¿Por qué HMAC-SHA256?

| Decisión | Justificación |
|----------|---------------|
| **HMAC** | Construcción estándar para MAC basada en hash |
| **SHA-256** | Resistente a colisiones, 256 bits de salida |
| **Clave separada** | NUNCA reutilizar clave de cifrado para MAC |
| **Tiempo constante** | `hmac.compare_digest()` evita timing attacks |

---

## 5.6. ¿Por qué Encrypt-then-MAC?

**Tres opciones de orden:**

1. **MAC-then-Encrypt** (malo)
   ```
   plaintext → MAC → encrypt(plaintext‖mac)
   ```
   ❌ Vulnerable a padding oracle

2. **Encrypt-and-MAC** (malo)
   ```
   plaintext → encrypt → ciphertext
   plaintext → MAC → tag
   ```
   ❌ MAC no protege el ciphertext

3. **Encrypt-then-MAC** (bueno) ✅
   ```
   plaintext → encrypt → ciphertext → MAC(ciphertext) → tag
   ```
   ✅ HMAC se verifica ANTES de descifrar
   ✅ Cualquier modificación → mismo error genérico
   ✅ No hay oráculo de padding

**Implementación:**
```python
# Cifrar
ciphertext = AES(plaintext)
tag = HMAC(ciphertext)
return ciphertext + tag

# Descifrar
verify_hmac(tag, ciphertext)  # ← PRIMERO
if hmac_ok:
    plaintext = AES.decrypt(ciphertext)  # ← DESPUÉS
else:
    raise IntegrityError  # ← Mismo error siempre
```

---

## 5.7. ¿Por qué HKDF para separación de claves?

**Problema:**
Usar misma clave para cifrar y autenticar = riesgo de interacción

**Solución:**
HKDF (HMAC-based Key Derivation Function)

```
clave_maestra (32 bytes)
    ↓ HKDF
clave_enc (32 bytes) + clave_mac (32 bytes)
```

**Beneficios:**
- Claves independientes (no relacionadas matemáticamente)
- Separación de dominio (`info` parameter)
- Estándar: RFC 5869

---

## 5.8. ¿Por qué Associated Data (AD)?

**AD = datos que se autentican pero NO se cifran**

**Ejemplo:**
```python
AD = f"entry|{vault_id}|{entry_id}"
hmac = HMAC(clave_mac, AD + IV + ciphertext)
```

**Previene:**
1. **Copy-paste de ciphertext entre entradas:**
   - Ciphertext de entrada A no es válido para entrada B (AD diferente)

2. **Manipulación de cabecera:**
   - Si atacante cambia `time_cost: 3` a `time_cost: 1`, falla HMAC

3. **Replay attacks:**
   - Ciphertext está vinculado a contexto específico

---

## 5.9. ¿Por qué Envelope Encryption?

**Arquitectura:**
```
Contraseña Maestra → KEK → DEK → Datos
```

**Beneficio 1: Cambio rápido de contraseña**
```
Sin envelope:
Cambiar contraseña → Re-cifrar 10,000 entradas → 100 segundos

Con envelope:
Cambiar contraseña → Re-envolver 1 DEK → 0.2 segundos
```

**Beneficio 2: Rotación de claves**
- Puedes cambiar tu contraseña regularmente sin penalización

**Beneficio 3: Separación de responsabilidades**
- KEK: derivada de contraseña (lenta a propósito)
- DEK: aleatoria (rápida para operaciones frecuentes)

---

# 6. PREGUNTAS Y RESPUESTAS

## Preguntas Técnicas Comunes

### P1: ¿Por qué normalizar contraseñas con NFKC?

**R:** Unicode permite representar el mismo carácter de múltiples formas:
```python
"ñ" = "n" + "˜" (precompuesta)
"ñ" = "n\u0303"  (n + tilde combinante)
```

Sin normalización:
```python
contraseña1 = "niño"  # ñ precompuesta
contraseña2 = "niño"  # ñ combinante
derive(contraseña1) ≠ derive(contraseña2)  # ¡Diferentes claves!
```

Con NFKC:
```python
normalize("niño") == normalize("niño")  # Siempre igual
```

---

### P2: ¿Por qué 128 bits de sal es suficiente?

**R:** 
- 2^128 = 340 trillones de posibles sales
- Imposible precalcular rainbow tables para todas
- NIST SP 800-132: mínimo 128 bits
- Overkill para prevenir colisiones (cumpleaños attack)

---

### P3: ¿Por qué el HMAC cubre la longitud del AD?

**R:** Evita ambigüedad de concatenación:
```python
# Sin longitud:
AD1="ab", data="cd" → hmac("ab" + "cd") = hmac("abcd")
AD1="abc", data="d" → hmac("abc" + "d") = hmac("abcd")
# ¡Mismo HMAC! (problema)

# Con longitud:
hmac(len("ab") + "ab" + "cd") ≠ hmac(len("abc") + "abc" + "d")
# Diferentes (correcto)
```

---

### P4: ¿Qué pasa si un bit del ciphertext se corrompe?

**R:**
1. HMAC no coincide
2. `verify_hmac()` lanza `IntegrityError`
3. NO se descifra nada
4. Usuario ve: "Fallo de autenticación"

**Importante:** No hay información sobre QUÉ falló (bit 10, bit 100, etc.)

---

### P5: ¿Por qué FileStorage usa `os.fsync()`?

**R:**
```python
# Sin fsync:
fh.write(data)       # Datos van al buffer del OS
fh.close()           # Puede no estar en disco aún
# Si se corta la luz aquí → datos perdidos

# Con fsync:
fh.write(data)
fh.flush()           # Flush buffer de Python
os.fsync(fh.fileno())  # Fuerza escritura al disco físico
# Datos garantizados en disco no-volátil
```

---

### P6: ¿Por qué `os.replace()` es atómico?

**R:** En sistemas POSIX y Windows:
```python
# Escritura normal (NO atómica):
open("vault.json", "w").write(data)
# Si falla a la mitad → archivo corrupto

# Escritura atómica:
open("vault.json.tmp", "w").write(data)
os.replace("vault.json.tmp", "vault.json")
# Si falla antes de replace → archivo viejo intacto
# Si falla después de replace → archivo nuevo completo
# NUNCA archivo a medio escribir
```

---

### P7: ¿Por qué DEK es de 64 bytes (no 32)?

**R:**
```
DEK = enc_key (32 bytes) + mac_key (32 bytes)
```
- 32 bytes para AES-256
- 32 bytes para HMAC-SHA256
- Total: 64 bytes

Separación de claves: NUNCA usar misma clave para cifrar y autenticar.

---

### P8: ¿Qué información filtra el archivo vault.json?

**R:** Información pública (no secreta):
- ✅ Algoritmo KDF usado ("argon2id")
- ✅ Parámetros KDF (time_cost, memory_cost, etc.)
- ✅ Sal (pública por diseño)
- ✅ Número de entradas
- ✅ Tamaños aproximados de entradas

Información NUNCA visible:
- ❌ Contraseña maestra
- ❌ Clave maestra derivada
- ❌ DEK
- ❌ Contenido de entradas (sitios, usuarios, contraseñas)

---

### P9: ¿Cuánto tiempo tomaría romper una contraseña?

**R:** Depende de la contraseña:

**Contraseña débil:** "password123" (en lista de 10 millones)
```
Argon2id: 200ms/intento
10,000,000 intentos × 0.2s = 2,000,000 segundos = 23 días (1 CPU)
Con 100 CPUs: ~6 horas
```

**Contraseña media:** 10 caracteres aleatorios minúsculas+números
```
36^10 = 3.6 × 10^15 combinaciones
Con 1,000 CPUs a 200ms/intento:
3.6 × 10^15 × 0.2s / 1000 = 22 millones de años
```

**Contraseña fuerte:** 16 caracteres con mayúsculas+minúsculas+números+símbolos
```
95^16 = 4.4 × 10^31 combinaciones
Tiempo: mayor que la edad del universo
```

---

### P10: ¿Es seguro para producción?

**R:** Es educativo, demuestra conceptos correctamente, pero para producción:

**Limitaciones:**
- Python no puede borrar claves de RAM de forma garantizada
- Sin sincronización multi-dispositivo
- Sin 2FA
- Sin recuperación de cuenta
- Metadatos visibles (número de entradas)

**Para producción, usar:**
- Bitwarden (open source, audited)
- 1Password (comercial, audited)
- KeePassXC (local, audited)

---

## Preguntas de Implementación

### P11: ¿Cómo añadirías soporte para S3 como backend?

**R:**
```python
class S3Storage(StorageBackend):
    def __init__(self, bucket: str, key: str):
        self.bucket = bucket
        self.key = key
        self.s3 = boto3.client('s3')
    
    def exists(self) -> bool:
        try:
            self.s3.head_object(Bucket=self.bucket, Key=self.key)
            return True
        except:
            return False
    
    def read(self) -> bytes:
        resp = self.s3.get_object(Bucket=self.bucket, Key=self.key)
        return resp['Body'].read()
    
    def write(self, data: bytes) -> None:
        self.s3.put_object(Bucket=self.bucket, Key=self.key, Body=data)
```

**Uso:**
```python
storage = S3Storage("my-vault-bucket", "vault.json")
vault = Vault.create(storage, "password")
# Todo funciona igual, pero datos en S3
```

**Conocimiento cero:** S3 solo ve bytes cifrados.

---

### P12: ¿Cómo añadirías autenticación de dos factores (2FA)?

**R:** Extender la autenticación sin cambiar el cifrado:

```python
def open_with_2fa(storage, password, totp_code):
    # 1. Verificar TOTP
    if not verify_totp(totp_code, stored_secret):
        raise InvalidTOTPError()
    
    # 2. Abrir normalmente
    return Vault.open(storage, password)
```

**Almacenar secreto TOTP:**
```python
# En vault.json (cifrado con KEK):
{
  ...
  "totp_secret_encrypted": "AQxK7pL..."
}
```

---

### P13: ¿Cómo implementarías compartir una entrada con otro usuario?

**R:** Usando criptografía de clave pública:

1. Cada usuario tiene par de claves RSA
2. Entrada compartida se cifra con clave simétrica temporal
3. Clave temporal se cifra con clave pública del destinatario
4. Destinatario descifra clave temporal con su clave privada

**Esquema:**
```
Entrada → AES(clave_temporal) → ciphertext
clave_temporal → RSA_encrypt(clave_publica_bob) → wrapped_key_bob
```

---

# 7. DEMOSTRACIÓN PRÁCTICA

## 7.1. Escenario de Demostración

### Script de demostración: `demo_defensa.py`

```python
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
```

---

## 7.2. Puntos Clave para la Defensa

### Preparación

1. **Ejecutar demo antes de la defensa:**
   ```powershell
   python demo_defensa.py
   ```

2. **Tener abiertos:**
   - `ejemplo.py` (demostración simple)
   - `gestor/vault.py` (clase principal)
   - `gestor/kdf.py` (derivación de claves)
   - `gestor/cipher.py` (cifrado)
   - `vault.json` (mostrar contenido cifrado)

3. **Preparar interfaz gráfica:**
   ```powershell
   python main_gui.py
   ```
   - Crear bóveda de demostración
   - Añadir 2-3 contraseñas
   - Mostrar funcionalidades

---

### Estructura de Presentación (10-15 minutos)

**1. Introducción (2 min)**
- ¿Qué es el proyecto?
- ¿Por qué es importante la criptografía en gestores de contraseñas?

**2. Arquitectura General (3 min)**
- Diagrama de capas (mostrar en GUIA_DEFENSA_PROYECTO.md)
- Módulos y responsabilidades
- Flujo de datos

**3. Componentes Criptográficos (5 min)**
- KDF (Argon2id): Por qué y cómo funciona
- AES-256-CBC: Implementación y seguridad
- HMAC-SHA256: Verificación de integridad
- Encrypt-then-MAC: Orden correcto
- Envelope Encryption: Ventajas

**4. Demostración Práctica (3-4 min)**
- Ejecutar `demo_defensa.py` O
- Mostrar GUI: crear, añadir, buscar, cambiar contraseña
- Abrir `vault.json`: mostrar que todo está cifrado

**5. Decisiones de Diseño (2 min)**
- Por qué Argon2id sobre PBKDF2
- Por qué Encrypt-then-MAC
- Por qué Envelope Encryption
- Conocimiento cero

---

### Respuestas a Preguntas Probables

**P: "¿Por qué no usar bcrypt?"**
**R:** Argon2id es más moderno y configurable. bcrypt tiene límite de 72 caracteres y menos resistencia a GPU. Argon2id ganó Password Hashing Competition 2015 y es recomendado por OWASP 2023+.

**P: "¿Qué pasa si olvido la contraseña maestra?"**
**R:** Imposible recuperar. Es conocimiento cero: sin la contraseña, no hay forma de derivar la clave maestra, por tanto no se puede descifrar la DEK. Esto es intencional para seguridad.

**P: "¿Por qué no usar solo SHA-256 para la contraseña?"**
**R:** SHA-256 es rápido (millones de hashes/segundo). Argon2id es lento (5 hashes/segundo). Eso hace ataques de fuerza bruta ~200,000 veces más costosos.

**P: "¿Qué tan seguro es contra quantum computing?"**
**R:** AES-256 es resistente (doblar tamaño de clave a AES-512 lo haría post-quantum). Argon2id no depende de problemas matemáticos vulnerables a quantum. HMAC-SHA256 es resistente.

**P: "¿Implementaste los algoritmos o usaste librerías?"**
**R:** Usé librerías probadas (`cryptography`, `argon2-cffi`). Implementar criptografía propia es peligroso. Seguí el principio: "No inventes tu propia cripto".

---

## 7.3. Checklist Pre-Defensa

### Verificaciones técnicas

- [ ] `pytest -v` pasa todos los tests
- [ ] `python ejemplo.py` ejecuta sin errores
- [ ] `python demo_defensa.py` ejecuta completo
- [ ] `python main_gui.py` abre correctamente
- [ ] `vault.json` se crea y es legible (JSON válido)
- [ ] Cambio de contraseña maestra funciona
- [ ] Manipular `vault.json` detecta error

### Preparación de materiales

- [ ] Imprimir/tener CUMPLIMIENTO_REQUISITOS.md
- [ ] Imprimir/tener esta GUIA_DEFENSA_PROYECTO.md
- [ ] Tener diagramas visibles
- [ ] Tener código abierto en editor
- [ ] Tener terminal lista para demos

### Conocimiento

- [ ] Explicar flujo completo de crear bóveda
- [ ] Explicar flujo de añadir contraseña
- [ ] Explicar por qué Encrypt-then-MAC
- [ ] Explicar Envelope Encryption
- [ ] Explicar por qué Argon2id
- [ ] Explicar Associated Data
- [ ] Responder: "¿Y si se corrompe un byte?"
- [ ] Responder: "¿Por qué no SHA-256 directo?"

---

# 8. GLOSARIO

| Término | Significado |
|---------|-------------|
| **KDF** | Key Derivation Function - convierte contraseña en clave |
| **Argon2id** | KDF memory-hard, ganadora PHC 2015 |
| **PBKDF2** | KDF basada en iteraciones, estándar NIST |
| **HKDF** | KDF para derivar subclaves, RFC 5869 |
| **AES-256-CBC** | Cifrado simétrico, 256 bits, modo CBC |
| **HMAC-SHA256** | Código de autenticación basado en SHA-256 |
| **EtM** | Encrypt-then-MAC, orden correcto de operaciones |
| **IV** | Initialization Vector, 128 bits aleatorios |
| **Sal** | Bytes aleatorios únicos, previene rainbow tables |
| **AD** | Associated Data, autenticado pero no cifrado |
| **KEK** | Key Encryption Key, envuelve la DEK |
| **DEK** | Data Encryption Key, cifra las entradas |
| **Envelope Encryption** | Jerarquía KEK→DEK→datos |
| **Conocimiento Cero** | Backend solo ve datos cifrados |
| **Padding Oracle** | Ataque que explota errores de padding |
| **Timing Attack** | Ataque que mide tiempos de ejecución |
| **Rainbow Table** | Tabla precalculada de hashes |
| **CSPRNG** | Cryptographically Secure PRNG |
| **NFKC** | Normalización Unicode |

---

# 9. COMANDOS ÚTILES PARA LA DEMO

```powershell
# Ejecutar demostración completa
python demo_defensa.py

# Ejecutar ejemplo educativo
python ejemplo.py

# Ejecutar interfaz gráfica
python main_gui.py

# Ejecutar todas las pruebas
pytest -v

# Crear bóveda desde CLI
python -m gestor.cli init

# Añadir contraseña con generador
python -m gestor.cli add github.com usuario --generate 24

# Buscar contraseña
python -m gestor.cli get github

# Listar todas
python -m gestor.cli list

# Ver archivo cifrado
Get-Content vault.json | ConvertFrom-Json | ConvertTo-Json -Depth 10

# Verificar que vault.json está cifrado
python -c "import json; print(json.load(open('vault.json'))['entries'])"
```

---

# 10. CONCLUSIÓN

Este proyecto demuestra:

✅ **Uso correcto de primitivas criptográficas:**
- KDF adaptativas (Argon2id/PBKDF2)
- Cifrado autenticado (AES-256-CBC + HMAC-SHA256)
- Encrypt-then-MAC

✅ **Arquitectura segura:**
- Envelope encryption
- Separación de claves
- Associated data
- Conocimiento cero

✅ **Implementación completa:**
- Backend extensible
- CLI y GUI
- Suite de pruebas
- Documentación exhaustiva

✅ **Cumplimiento de requisitos:**
- Todos los puntos del enunciado implementados
- Estándares modernos (OWASP, NIST)
- Código limpio y mantenible

---

**¡ÉXITO EN TU DEFENSA!** 🎓🔐

---

*Documento preparado el 24 de Noviembre de 2024*
*Proyecto: Gestor Seguro de Contraseñas - KDF y Almacenamiento Cero-Conocimiento*
