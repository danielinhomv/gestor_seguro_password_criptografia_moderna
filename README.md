# Gestor Seguro de Contraseñas

Gestor local de contraseñas con interfaz gráfica. Protege las entradas con una contraseña maestra y criptografía autenticada. El proyecto implementa KDF adaptativas (Argon2id y PBKDF2-HMAC-SHA256), AES-256-CBC, HMAC-SHA256 y cifrado de sobre (*envelope encryption*).

> Proyecto académico. No ha sido auditado para uso en producción.

## Requisitos

- Windows (los comandos de esta guía usan PowerShell).
- Python 3.10 o posterior.
- Acceso a Internet para instalar las dependencias.

## Instalación y ejecución

Desde una terminal abierta en la carpeta del proyecto:

```powershell
# Crear un entorno virtual e instalar las dependencias
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Iniciar la interfaz gráfica:

```powershell
.\.venv\Scripts\python.exe main_gui.py
```

También se puede ejecutar `INICIAR_GUI.bat` con doble clic **después** de crear `.venv` e instalar las dependencias. El archivo BAT es un lanzador opcional; no crea el entorno virtual ni instala paquetes.

Otros comandos útiles:

```powershell
# Ejecutar las pruebas automatizadas
.\.venv\Scripts\python.exe -m pytest -v

# Ejecutar la demostración de consola
.\.venv\Scripts\python.exe ejemplo.py

# Alternativa para iniciar la interfaz como módulo
.\.venv\Scripts\python.exe -m gestor.gui
```

El manual con el flujo de uso de la interfaz está en [Manual_de_Usuario.md](Manual_de_Usuario.md).

## Arquitectura del proyecto

| Archivo o carpeta | Responsabilidad |
|---|---|
| `gestor/kdf.py` | Genera sales, deriva la clave maestra mediante Argon2id o PBKDF2 y deriva subclaves con HKDF. |
| `gestor/cipher.py` | Cifra y descifra con AES-256-CBC y autentica los datos con HMAC-SHA256. |
| `gestor/vault.py` | Coordina la bóveda, sus claves y las operaciones sobre entradas. |
| `gestor/storage.py` | Almacenamiento local mediante escritura atómica y backend en memoria para pruebas. |
| `gestor/errors.py` | Excepciones del proyecto. |
| `gestor/gui.py`, `main_gui.py` | Interfaz Tkinter y punto de entrada de la aplicación. |
| `tests/` | Pruebas automatizadas de KDF, cifrado y bóveda. |
| `ejemplo.py` | Demostración del flujo de uso. |

El almacenamiento recibe los datos serializados de la bóveda ya cifrados. `StorageBackend` permite añadir otros backends, pero este proyecto incluye almacenamiento local y en memoria; no incluye un servicio remoto.

## Modelo criptográfico

```text
contraseña maestra
  └─ normalización NFKC + sal aleatoria de 16 bytes
       └─ Argon2id (por defecto: t=3, m=64 MiB, p=4)
          o PBKDF2-HMAC-SHA256 (por defecto: 600 000 iteraciones)
            └─ clave maestra de 32 bytes (256 bits)
                 └─ HKDF-SHA256: KEK de cifrado + KEK de autenticación
                      └─ envuelve una DEK aleatoria de 64 bytes
                           └─ la DEK cifra y autentica las entradas
```

La DEK se separa en claves independientes para cifrado y autenticación. Para cada objeto, el programa cifra con AES-256-CBC y padding PKCS#7, usando un IV aleatorio de 16 bytes, y calcula un HMAC-SHA256. La verificación del HMAC ocurre **antes** del descifrado (Encrypt-then-MAC); también se autentican la versión del formato y los datos asociados (AD).

El AD vincula el envoltorio de la DEK con la cabecera de la bóveda y cada entrada con su `vault_id` y `entry_id`. Así, cambiar esos datos o mover un ciphertext a otra entrada hace fallar la autenticación. La comparación del HMAC usa `compare_digest`.

### Cambio de contraseña maestra

Al cambiar la contraseña, se genera una nueva sal y se deriva una nueva clave maestra/KEK. La aplicación vuelve a envolver la misma DEK y guarda la nueva cabecera; **no vuelve a cifrar todas las entradas**. Por eso el coste del cambio no depende de la cantidad de entradas. Una contraseña incorrecta no permite desenvolver la DEK y la apertura falla.

### Integridad y versiones de la bóveda

El formato actual es la versión 2 e incluye un HMAC del inventario de entradas, que permite detectar entradas añadidas, eliminadas o alteradas. Las bóvedas versión 1 se migran al abrirlas; como esa versión no autenticaba el inventario completo, no es posible detectar manipulaciones realizadas antes de su primera migración. El HMAC tampoco detecta que un servidor devuelva una copia antigua completa (rollback).

## Requisitos del proyecto académico

| Requisito | Implementación |
|---|---|
| Gestor con operaciones sobre contraseñas | Crear, abrir, añadir, consultar, buscar, actualizar y eliminar entradas (`gestor/vault.py`, `gestor/gui.py`). |
| KDF adaptativas y sal aleatoria | Argon2id o PBKDF2-HMAC-SHA256; sal de 128 bits (`gestor/kdf.py`). |
| Cifrado AES-256-CBC | Cifrado de DEK envuelta y entradas (`gestor/cipher.py`, `gestor/vault.py`). |
| Integridad HMAC-SHA256 | Autenticación Encrypt-then-MAC de los objetos e inventario (`gestor/cipher.py`, `gestor/vault.py`). |
| Almacenamiento de conocimiento cero | El backend local guarda parámetros públicos y datos cifrados; no recibe la contraseña maestra ni el texto plano. |
| Verificación automatizada | Pruebas para KDF, cifrado, integridad, operaciones y cambios de contraseña (`tests/`). |

## Pruebas

Ejecuta la suite desde la raíz:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Las pruebas cubren, entre otros casos, la derivación de claves y parámetros rechazados; cifrado/descifrado, IV aleatorio y detección de modificaciones; contraseña incorrecta; manipulación o eliminación de entradas; cambio de contraseña maestra; migración de bóvedas antiguas; y que el archivo almacenado no contenga las entradas en texto plano.

Los parámetros reducidos definidos en `tests/conftest.py` se usan solo para acelerar las pruebas. **No son los parámetros predeterminados de la aplicación.**

## Límites conocidos

- El proyecto guarda bóvedas en un archivo local. La abstracción de almacenamiento permite implementar un backend remoto, pero no hay sincronización ni servidor incluidos.
- El HMAC de inventario no evita la restauración de una copia antigua completa de la bóveda.
- Python no garantiza el borrado seguro de claves inmutables de la memoria.
- Algunos metadatos, como el número y tamaño aproximado de las entradas, pueden ser visibles.
- AES-CBC con HMAC se utiliza para cumplir la especificación académica; un diseño nuevo podría optar por un cifrado autenticado (AEAD).

## Repositorio y entrega

Repositorio remoto: **añadir aquí el enlace activo de GitHub o GitLab**.

El README documenta instalación, ejecución y pruebas. No sustituye el informe técnico PDF ni la presentación solicitados para la entrega académica; esos archivos deben incluirse por separado en el paquete final.

## Referencias técnicas

- Argon2: [RFC 9106](https://www.rfc-editor.org/rfc/rfc9106)
- PBKDF2: [RFC 8018](https://www.rfc-editor.org/rfc/rfc8018)
- HKDF: [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869)
- HMAC: [RFC 2104](https://www.rfc-editor.org/rfc/rfc2104)
- AES: [NIST FIPS 197](https://csrc.nist.gov/pubs/fips/197/final)
- Modo CBC: [NIST SP 800-38A](https://csrc.nist.gov/pubs/sp/800/38/a/final)
- Licencia: [LICENSE](LICENSE)
