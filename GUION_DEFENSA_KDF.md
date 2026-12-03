# 🎤 GUION DE DEFENSA - DERIVACIÓN DE CLAVES (KDF)

**Duración estimada:** 5-7 minutos

---

## 📖 INTRODUCCIÓN (30 segundos)

**"Buenos días/tardes. Mi nombre es [TU NOMBRE] y voy a explicar la implementación de la Derivación de Claves en el Gestor Seguro de Contraseñas."**

**"El problema que resuelvo es el siguiente: las contraseñas de los usuarios son débiles y predecibles. Mi responsabilidad es convertir esas contraseñas débiles en claves criptográficas fuertes de 256 bits que sean imposibles de adivinar."**

**"Para esto implementé dos algoritmos KDF: Argon2id como principal y PBKDF2 como alternativa, ambos con sal aleatoria única por bóveda."**

---

## 🏗️ ARQUITECTURA (1 minuto)

**"El módulo que implementé se llama `kdf.py` y tiene 111 líneas de código. Está organizado en una clase principal llamada `KdfParams` y cuatro funciones clave."**

[MOSTRAR en pantalla: `gestor/kdf.py` abierto]

**"El flujo general funciona así:"**

[DIBUJAR o SEÑALAR diagrama mientras explicas]

**"Primero, el usuario ingresa su contraseña, por ejemplo 'MiPassword123'. Esta contraseña pasa por una normalización Unicode llamada NFKC para evitar problemas de codificación."**

**"Luego genero una sal aleatoria de 128 bits usando el generador criptográficamente seguro del sistema operativo. Esta sal es única para cada bóveda."**

**"Después aplico Argon2id, que es un algoritmo memory-hard. Esto significa que requiere 64 megabytes de RAM para funcionar, lo cual lo hace resistente a ataques con GPU y ASIC."**

**"El resultado es una clave maestra de 256 bits. Esta clave la separo en dos subclaves usando HKDF: una para cifrado AES y otra para autenticación HMAC. Nunca uso la misma clave para dos propósitos."**

---

## 🔐 COMPONENTES PRINCIPALES (3 minutos)

### 1. Clase KdfParams (45 segundos)

[MOSTRAR código de la clase]

**"La clase `KdfParams` encapsula todos los parámetros públicos de la derivación. Es un dataclass inmutable, lo que significa que una vez creado, no se puede modificar. Esto es importante para seguridad."**

**"Los atributos principales son:"**
- **"El algoritmo: 'argon2id' o 'pbkdf2-sha256'"**
- **"La sal: 16 bytes aleatorios"**
- **"Los parámetros de Argon2id: time_cost que son las iteraciones, memory_cost que es la RAM en kilobytes, y parallelism que son los hilos de CPU"**
- **"Para PBKDF2: el número de iteraciones, que por defecto es 600 mil según OWASP 2023"**

**"Esta clase tiene tres métodos importantes:"**

**"El método `new()` que es un factory method. Cuando lo llamo, automáticamente genera una sal aleatoria nueva, aplica los valores por defecto según el algoritmo elegido, y valida que los parámetros sean seguros."**

**"El método `validate()` que verifica los límites mínimos de seguridad. Por ejemplo, Argon2id debe tener al menos 8 megabytes de memoria y PBKDF2 debe tener mínimo 100 mil iteraciones. Si los parámetros son débiles, lanza una excepción."**

**"Y los métodos `to_dict()` y `from_dict()` para serializar a JSON y guardar en el archivo vault.json."**

### 2. Función generate_salt() (30 segundos)

[MOSTRAR código]

**"Esta función es muy simple pero crítica. Genera sal criptográficamente segura."**

```python
def generate_salt(length: int = 16) -> bytes:
    if length < 16:
        raise WeakParametersError("Sal muy corta")
    return secrets.token_bytes(length)
```

**"Lo importante aquí es que uso el módulo `secrets`, NO el módulo `random`. ¿Por qué?"**

**"Porque `random` es pseudoaleatorio y predecible, está diseñado para simulaciones y juegos. En cambio, `secrets` usa el generador criptográficamente seguro del sistema operativo, que es impredecible y seguro para criptografía."**

**"La sal es de 128 bits, que son 2 elevado a 128 posibilidades. Esto es 340 trillones de posibles sales, lo cual hace imposible precalcular tablas de hashes para todas las combinaciones."**

### 3. Función _normalize_password() (30 segundos)

[MOSTRAR código]

**"Esta función normaliza contraseñas Unicode con NFKC. ¿Por qué es necesario?"**

**"Porque Unicode permite representar el mismo carácter de múltiples formas. Por ejemplo, la letra ñ puede ser un carácter precompuesto, o puede ser la letra n más una tilde combinante."**

**"Sin normalización, si un usuario escribe 'niño' de una forma y luego lo intenta de otra forma, derivaría claves diferentes y no podría abrir su bóveda."**

**"NFKC garantiza que siempre se use la misma representación canónica, entonces 'niño' siempre será igual sin importar cómo se escribió."**

### 4. Función derive_master_key() (1 minuto)

[MOSTRAR código]

**"Esta es la función principal. Recibe la contraseña del usuario y los parámetros KDF, y retorna la clave maestra de 256 bits."**

**"Primero valida que los parámetros sean seguros llamando a `validate()`. Luego normaliza la contraseña con NFKC."**

**"Después pregunta: ¿qué algoritmo usar?"**

**"Si es Argon2id, llama a `hash_secret_raw` de la librería argon2-cffi con estos parámetros:"**
- **"secret: la contraseña normalizada"**
- **"salt: los 16 bytes de sal"**
- **"time_cost: 3 iteraciones"**
- **"memory_cost: 65536 kilobytes, que son 64 megabytes"**
- **"parallelism: 4 hilos"**
- **"hash_len: 32 bytes, que son 256 bits"**
- **"type: Type.ID, que es Argon2id"**

**"Argon2id tarda aproximadamente 200 milisegundos en mi máquina. Esto es lento A PROPÓSITO. Hace que probar un millón de contraseñas tarde 55 horas en una sola CPU."**

**"Si el algoritmo es PBKDF2, uso `hashlib.pbkdf2_hmac` con SHA256, 600 mil iteraciones y 32 bytes de salida."**

**"El resultado en ambos casos es una clave de 256 bits que es completamente aleatoria y determinista: misma contraseña más misma sal siempre da el mismo resultado."**

### 5. Función derive_subkeys() (45 segundos)

[MOSTRAR código]

**"Esta función toma la clave maestra y la separa en dos subclaves independientes usando HKDF, que es una función de derivación de claves basada en HMAC estandarizada en RFC 5869."**

**"Le pido 64 bytes de salida: los primeros 32 bytes son para la clave de cifrado AES, y los siguientes 32 bytes son para la clave de autenticación HMAC."**

**"¿Por qué separar? Porque es una regla de oro en criptografía: NUNCA reutilizar la misma clave para cifrar y autenticar. Cada clave debe tener un propósito único."**

**"HKDF usa un parámetro llamado 'info' que es 'gestor-seguro/v1/' más el propósito. Esto se llama separación de dominio: garantiza que las claves derivadas para propósitos diferentes nunca sean iguales aunque use la misma clave maestra."**

---

## 💡 DECISIONES CRIPTOGRÁFICAS (1-2 minutos)

**"Ahora explico las decisiones de diseño y por qué las tomé:"**

### ¿Por qué Argon2id? (30 segundos)

**"Elegí Argon2id como algoritmo principal por tres razones:"**

**"Primero, es memory-hard. Requiere 64 megabytes de RAM para funcionar. Esto lo hace resistente a ataques con GPU y ASIC, porque los atacantes no pueden paralelizar millones de derivaciones en hardware especializado sin tener gigabytes de RAM."**

**"Segundo, es el ganador de la Password Hashing Competition del año 2015 y es la recomendación oficial de OWASP desde 2023."**

**"Tercero, es un híbrido de Argon2i y Argon2d, lo cual lo hace resistente tanto a side-channel attacks como a ataques con GPU."**

### ¿Por qué PBKDF2 como alternativa? (20 segundos)

**"Incluí PBKDF2 por compatibilidad. Es aprobado por NIST en el estándar SP 800-132 y es compatible con FIPS, que algunos entornos gubernamentales o corporativos requieren."**

**"La desventaja es que NO es memory-hard, solo usa alrededor de 1 kilobyte de RAM, entonces es más vulnerable a GPU. Pero con 600 mil iteraciones sigue siendo seguro."**

### ¿Por qué sal aleatoria? (30 segundos)

**"La sal previene ataques con rainbow tables, que son tablas precalculadas de hashes de contraseñas comunes."**

**"Sin sal, si dos usuarios tienen la misma contraseña, derivarían la misma clave. Un atacante podría precalcular los hashes de un millón de contraseñas comunes y compararlos contra todas las bóvedas."**

**"Con sal única por bóveda, aunque dos usuarios tengan 'password123', sus claves serán completamente diferentes. El atacante tiene que probar cada contraseña contra cada bóveda individualmente."**

**"Y como tengo 2 elevado a 128 posibles sales, es imposible precalcular tablas para todas."**

### Validación de límites (20 segundos)

**"Implementé validación de límites mínimos para prevenir ataques de degradación."**

**"Si un atacante modifica el archivo vault.json y cambia los parámetros a valores débiles, por ejemplo reducir time_cost de 3 a 1, mi código lo detecta en el método `validate()` y rechaza abrir la bóveda."**

**"Los mínimos que valido son según los estándares NIST y OWASP."**

---

## 🎯 DEMOSTRACIÓN (1 minuto - OPCIONAL)

[SI TIENES TIEMPO]

**"Les voy a mostrar cómo funciona en la práctica."**

[EJECUTAR: `python demo_defensa.py`]

**"Aquí pueden ver:"**
- **"La sal generada es diferente cada vez"**
- **"La derivación con Argon2id tarda aproximadamente 200 milisegundos"**
- **"La clave maestra resultante es de 32 bytes"**
- **"Y HKDF separa en dos claves independientes de 32 bytes cada una"**

[MOSTRAR vault.json]

**"Y aquí en el archivo vault.json pueden ver que la sal se guarda en texto claro. Esto es intencional, la sal NO es secreta, su propósito es prevenir rainbow tables, no ocultar información."**

---

## 📊 ESTÁNDARES Y CUMPLIMIENTO (30 segundos)

**"Mi implementación cumple con múltiples estándares internacionales:"**

[MOSTRAR tabla o mencionar]

- **"NIST SP 800-132 para derivación de claves basada en contraseñas"**
- **"RFC 9106 para parámetros de Argon2id"**
- **"RFC 5869 para HKDF"**
- **"OWASP 2023 para las 600 mil iteraciones de PBKDF2"**

**"Los valores que uso son:"**
- **"Sal: 128 bits, mínimo recomendado por NIST"**
- **"Argon2id: 64 megabytes de memoria, 3 iteraciones, 4 hilos paralelizados"**
- **"PBKDF2: 600 mil iteraciones, que es el estándar actual de OWASP"**

---

## 🎓 CONCLUSIÓN (20 segundos)

**"En resumen, implementé un sistema de derivación de claves seguro que:"**

**"Uno: Convierte contraseñas débiles en claves criptográficas fuertes de 256 bits."**

**"Dos: Usa Argon2id que es resistente a GPU y ASIC por ser memory-hard."**

**"Tres: Incluye sal aleatoria única que previene rainbow tables."**

**"Cuatro: Separa las claves con HKDF para nunca reutilizar la misma clave para dos propósitos."**

**"Y cinco: Valida límites mínimos para prevenir ataques de degradación."**

**"El resultado es que un atacante necesitaría años para romper una contraseña fuerte, incluso con hardware especializado."**

**"Gracias. ¿Tienen alguna pregunta?"**

---

## ❓ RESPUESTAS A PREGUNTAS PROBABLES

### P: "¿Por qué no usar solo SHA-256?"

**"Excelente pregunta. SHA-256 es un hash criptográfico diseñado para ser RÁPIDO. Una GPU moderna puede calcular un millón de hashes SHA-256 por segundo."**

**"En cambio, Argon2id tarda 200 milisegundos por cada derivación. Esto hace los ataques de fuerza bruta 200 mil veces más costosos."**

**"Si un atacante intenta adivinar contraseñas con SHA-256, prueba un millón en un segundo. Con Argon2id, ese mismo millón le tomaría 55 horas."**

---

### P: "¿La sal es secreta?"

**"No, la sal NO es secreta, es pública. Se guarda en vault.json sin cifrar."**

**"El propósito de la sal no es ocultar información, sino prevenir ataques con rainbow tables."**

**"Una rainbow table es una tabla precalculada de hashes de contraseñas comunes. Sin sal, un atacante calcularía una vez 'password123' y lo compararía contra todas las bóvedas."**

**"Con sal única, tiene que calcular 'password123' + sal_A, luego 'password123' + sal_B, etc. para cada bóveda. No puede reutilizar cálculos."**

**"El secreto es la CONTRASEÑA, no la sal."**

---

### P: "¿Cuánto tiempo tomaría romper una contraseña fuerte?"

**"Depende de la fortaleza de la contraseña."**

**"Si es una contraseña débil como 'password123' que está en listas de contraseñas comunes, con 100 CPUs en paralelo tomaría aproximadamente 6 horas probar las 10 millones de contraseñas más comunes."**

**"Pero si es una contraseña fuerte de 12 caracteres aleatorios con letras, números y símbolos, hay 95 elevado a 12 combinaciones posibles, que son 540 trillones."**

**"Con mil CPUs trabajando en paralelo, esto tomaría aproximadamente 34 mil años."**

**"Y si la contraseña tiene 16 caracteres aleatorios, tomaría más tiempo que la edad del universo."**

---

### P: "¿Por qué HKDF en lugar de derivar directamente?"

**"Por dos razones: estándar y separación de dominio."**

**"Primero, HKDF es un estándar RFC 5869 diseñado específicamente para derivar múltiples claves desde un secreto maestro. Usar un estándar probado es más seguro que inventar mi propio método."**

**"Segundo, HKDF usa un parámetro llamado 'info' que permite separación de dominio. Yo paso 'gestor-seguro/v1/key-encryption-key' como info, lo cual garantiza que si en el futuro derivo claves para otro propósito con diferente info, nunca sean iguales aunque use la misma clave maestra."**

**"Esto previene interacciones inesperadas entre diferentes usos de la misma clave."**

---

### P: "¿Por qué normalización NFKC?"

**"Unicode permite representar caracteres de múltiples formas. Por ejemplo, la letra 'ñ' puede ser un solo carácter precompuesto, o puede ser la letra 'n' más un carácter combinante de tilde."**

**"Visualmente se ven iguales, pero internamente son bytes diferentes."**

**"Si un usuario escribe su contraseña con 'ñ' precompuesta la primera vez, y luego su teclado la escribe con 'ñ' combinante la segunda vez, derivaría claves diferentes y no podría abrir su bóveda."**

**"NFKC normaliza a una forma canónica estándar, entonces 'niño' siempre es exactamente los mismos bytes sin importar cómo se escribió."**

---

### P: "¿Qué pasa si cambio los parámetros de Argon2id en vault.json?"

**"Mi código lo detectaría y rechazaría abrir la bóveda."**

**"Cuando abro una bóveda, leo los parámetros del archivo JSON y llamo a `params.validate()`. Este método verifica que los parámetros cumplan los mínimos de seguridad."**

**"Si un atacante modificó time_cost de 3 a 1 para hacer la derivación más rápida, el método `validate()` lanza una excepción `WeakParametersError` y no permite continuar."**

**"Además, los parámetros están incluidos en el Associated Data del HMAC de la DEK envuelta, entonces modificarlos también haría fallar la verificación de integridad."**

---

## 📝 CONSEJOS PARA LA PRESENTACIÓN

### ANTES de empezar:
1. **Respira profundo**
2. **Ten abierto** `gestor/kdf.py` en tu editor
3. **Ten listo** el diagrama o lo dibujas en pizarra
4. **Practica** el tiempo (5-7 minutos)

### DURANTE la presentación:
1. **Habla despacio y claro**
2. **Mira al profesor** (no leas todo del papel)
3. **Señala el código** cuando lo menciones
4. **Usa tus manos** para enfatizar puntos importantes
5. **Si te trabas**, respira y continúa

### Al EXPLICAR código:
- **NO leas línea por línea**
- **Resume** qué hace cada función
- **Enfatiza** las decisiones de seguridad
- **Menciona** los estándares que sigues

### Si NO sabes una respuesta:
**"Es una buena pregunta. Mi implementación cubre [lo que hiciste], pero reconozco que [lo que pregunta] sería una mejora para producción."**

---

## 🎯 ESTRUCTURA MENTAL

**Memoriza este orden:**

1. **¿QUÉ?** → Derivar contraseñas débiles en claves fuertes
2. **¿CÓMO?** → Argon2id + sal + HKDF
3. **¿POR QUÉ Argon2id?** → Memory-hard, resistente GPU
4. **¿POR QUÉ sal?** → Prevenir rainbow tables
5. **¿POR QUÉ HKDF?** → Separar claves (AES ≠ HMAC)
6. **¿RESULTADO?** → 55 horas para 1M contraseñas

---

## ⏱️ TIMING SUGERIDO

| Sección | Tiempo | Contenido clave |
|---------|--------|-----------------|
| Introducción | 30 seg | Qué resuelves |
| Arquitectura | 1 min | Flujo general |
| Clase KdfParams | 45 seg | Parámetros y validación |
| generate_salt | 30 seg | CSPRNG vs random |
| normalize_password | 30 seg | Unicode NFKC |
| derive_master_key | 1 min | Argon2id/PBKDF2 |
| derive_subkeys | 45 seg | HKDF separación |
| Decisiones | 1-2 min | Por qués principales |
| Demo (opcional) | 1 min | Mostrar ejecución |
| Estándares | 30 seg | NIST, RFC, OWASP |
| Conclusión | 20 seg | Resumen de logros |

**Total:** 5-7 minutos

---

## ✅ CHECKLIST FINAL

Antes de tu defensa, verifica:

- [ ] Practicaste en voz alta al menos 2 veces
- [ ] Tienes `gestor/kdf.py` abierto
- [ ] Tienes `vault.json` para mostrar sal
- [ ] Sabes dónde está cada función en el código
- [ ] Memorizaste los números clave:
  - [ ] 128 bits de sal
  - [ ] 256 bits de clave
  - [ ] 64 MB de memoria Argon2id
  - [ ] 600,000 iteraciones PBKDF2
  - [ ] ~200ms de tiempo de derivación
- [ ] Puedes explicar memory-hard
- [ ] Puedes explicar rainbow tables
- [ ] Puedes explicar por qué separar claves

---

## 💪 FRASES DE CONFIANZA

Si te sientes nervioso, recuerda:

**"Implementé esto correctamente. Sé cómo funciona. Sigo estándares internacionales. Puedo explicarlo."**

---

**¡MUCHA SUERTE EN TU DEFENSA!** 🎓🚀

Respira, confía en tu trabajo, y explica con claridad. 
¡Lo vas a hacer excelente!
