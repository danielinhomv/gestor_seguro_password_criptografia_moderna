# 🎨 INTERFAZ GRÁFICA - GESTOR SEGURO

## 🚀 Cómo Ejecutar

### 1. Preparar el entorno (solo la primera vez)

```powershell
# Crear un entorno virtual
python -m venv .venv

# Instalar las dependencias del proyecto
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si el entorno virtual del grupo tiene otro nombre, como `.venv-local`, reemplaza `.venv` por ese
nombre en los comandos.

### 2. Ejecutar la interfaz gráfica

```powershell
# Opción 1: Ejecutar el archivo principal
.\.venv\Scripts\python.exe main_gui.py

# Opción 2: Módulo directo
.\.venv\Scripts\python.exe -m gestor.gui
```

También puedes iniciar `INICIAR_GUI.bat` después de crear el entorno `.venv`.

---

## 🎯 Características de la Interfaz

### ✨ Ventana de Login

- **Crear bóveda nueva:** Primera vez o crear nueva bóveda
- **Abrir bóveda existente:** Desbloquear con contraseña maestra
- **Ruta del archivo:** Puedes indicar o cambiar la ubicación de `vault.json`

### 🗄️ Ventana Principal

#### **Gestión de Contraseñas**
- ➕ **Añadir contraseña:** Con generador automático de contraseñas seguras
- 👁️ **Ver detalles:** Doble clic en cualquier entrada
- ✏️ **Editar:** Modificar sitio, usuario, contraseña o notas
- 🗑️ **Eliminar:** Con confirmación para evitar borrados accidentales

#### **Funciones Especiales**
- 🔍 **Búsqueda en tiempo real:** Filtra mientras escribes
- 📋 **Copiar al portapapeles:** Desde el botón 📋 junto a la contraseña en la ventana de detalles
- 👁️/🙈 **Mostrar/Ocultar:** Toggle para revelar contraseñas
- 🔑 **Cambiar contraseña maestra:** Sin re-cifrar todas las entradas

#### **Interfaz Intuitiva**
- 🎨 Diseño moderno con emojis
- 📊 Barra de estado con información útil
- ⌨️ Atajos de teclado (Enter en login)
- 🔒 Cierre seguro con bloqueo de bóveda

---

## 📸 Guía Visual de Uso

### **Paso 1: Pantalla de Inicio**

```
┌──────────────────────────────────────┐
│      🔐 Gestor Seguro                │
│  Protege tus contraseñas con         │
│  criptografía moderna                │
│                                      │
│  ┌─ Archivo de Bóveda ─────────┐    │
│  │ vault.json                  │    │
│  └─────────────────────────────┘    │
│                                      │
│  ┌─ Contraseña Maestra ────────┐    │
│  │ ●●●●●●●●●●●●               │    │
│  └─────────────────────────────┘    │
│                                      │
│  [🔓 Abrir Bóveda] [✨ Crear Nueva] │
│                                      │
│  💡 Primera vez: haz clic en         │
│     'Crear Nueva'                    │
└──────────────────────────────────────┘
```

### **Paso 2: Ventana Principal**

```
┌────────────────────────────────────────────────────────────┐
│ 🔐 Gestor Seguro - vault.json                              │
├────────────────────────────────────────────────────────────┤
│ [➕ Añadir] [🔄 Actualizar] [🔑 Cambiar Pass]    [🔒 Cerrar]│
│ 🔍 Buscar: [________________]                               │
├────────────────────────────────────────────────────────────┤
│ 🌐 Sitio      │ 👤 Usuario    │ ⚡ Acciones               │
├────────────────────────────────────────────────────────────┤
│ github.com    │ gladys        │ 👁️ Ver  📋 Copiar  ✏️ Editar  🗑️ Eliminar │
│ gmail.com     │ user@mail.com │ 👁️ Ver  📋 Copiar  ✏️ Editar  🗑️ Eliminar │
│ facebook.com  │ miuser        │ 👁️ Ver  📋 Copiar  ✏️ Editar  🗑️ Eliminar │
└────────────────────────────────────────────────────────────┘
│ Total: 3 contraseña(s)                                     │
└────────────────────────────────────────────────────────────┘
```

La columna **Acciones** muestra etiquetas informativas, no botones individuales. Para abrir los
detalles y sus botones, haz doble clic en la fila de la entrada.

### **Paso 3: Añadir Contraseña**

```
┌──────────────────────────────────────┐
│ ➕ Añadir Contraseña                  │
├──────────────────────────────────────┤
│ 🌐 Sitio:                             │
│ [github.com________________]          │
│                                       │
│ 👤 Usuario:                           │
│ [miusuario________________]           │
│                                       │
│ 🔑 Contraseña:                        │
│ [__________________] [🎲 Generar]     │
│                                       │
│ 📝 Notas:                             │
│ ┌─────────────────────────┐          │
│ │ Token 2FA: ABCD1234     │          │
│ │                         │          │
│ └─────────────────────────┘          │
│                                       │
│    [💾 Guardar]  [Cancelar]          │
└──────────────────────────────────────┘
```

### **Paso 4: Ver Detalles (Doble Clic)**

```
┌──────────────────────────────────────┐
│ 🔑 github.com                         │
├──────────────────────────────────────┤
│ 🌐 Sitio:       github.com            │
│ 👤 Usuario:     gladys                │
│ 🔑 Contraseña:  [●●●●●●●] [👁️] [📋]  │
│ 📝 Notas:       Token 2FA: ABCD1234  │
│                                       │
│   [✏️ Editar] [🗑️ Eliminar] [Cerrar]  │
└──────────────────────────────────────┘
```

---

## 🎮 Flujo de Trabajo Típico

### **Primera Vez (Crear Bóveda)**

1. Ejecutar `.\.venv\Scripts\python.exe main_gui.py` o iniciar `INICIAR_GUI.bat`
2. Ingresar contraseña maestra (mínimo 8 caracteres)
3. Clic en **✨ Crear Nueva**
4. ¡Listo! Ya puedes añadir contraseñas

### **Uso Diario**

1. Ejecutar `.\.venv\Scripts\python.exe main_gui.py` o iniciar `INICIAR_GUI.bat`
2. Ingresar contraseña maestra
3. Clic en **🔓 Abrir Bóveda**
4. Busca el sitio o usuario en el campo de búsqueda
5. Haz doble clic en la entrada para abrir sus detalles
6. Usa **👁️** para mostrar u ocultar la contraseña, o **📋** para copiarla
7. Pega donde la necesites (Ctrl+V)

### **Añadir Nueva Contraseña**

1. Clic en **➕ Añadir Contraseña**
2. Rellenar sitio y usuario
3. Clic en **🎲 Generar** para crear contraseña segura
4. (Opcional) Añadir notas
5. Clic en **💾 Guardar**

### **Editar Contraseña Existente**

1. Doble clic en la entrada
2. Clic en **✏️ Editar**
3. Modificar campos necesarios
4. Clic en **💾 Guardar**

### **Cambiar Contraseña Maestra**

1. Clic en **🔑 Cambiar Contraseña Maestra**
2. Ingresar nueva contraseña (2 veces)
3. Clic en **💾 Cambiar**
4. ✅ La próxima vez usa la nueva contraseña

---

## ⌨️ Atajos de Teclado

| Acción | Atajo |
|--------|-------|
| Abrir bóveda (login) | `Enter` |
| Buscar | Click en campo búsqueda |
| Ver detalles | Doble clic en entrada |
| Cerrar ventana de detalles | Botón **Cerrar** |

---

## 🔒 Seguridad en la Interfaz

### ✅ **Características de Seguridad**

- **Contraseñas ocultas por defecto:** Mostradas como `●●●●●●`
- **Mostrar/ocultar:** El botón 👁️/🙈 alterna entre ambos estados; la contraseña queda visible hasta volver a ocultarla o cerrar los detalles
- **Confirmación de borrado:** Evita eliminaciones accidentales
- **Bloqueo al cerrar:** La bóveda se bloquea automáticamente
- **Aviso temporal:** El mensaje de copiado desaparece en 3 segundos; esto no borra la contraseña
  del portapapeles. El contenido permanece hasta que se reemplace o se borre manualmente.

### ⚠️ **Buenas Prácticas**

- No dejes la aplicación abierta sin supervisión
- Cierra la bóveda cuando termines (`🔒 Cerrar Bóveda`)
- No tomes capturas de pantalla con contraseñas visibles
- Después de pegar la contraseña, borra el portapapeles manualmente o reemplázalo copiando un texto
  no sensible; el temporizador solo oculta el aviso de la aplicación.

---

## 🛠️ Solución de Problemas

### **Error: "No module named 'tkinter'"**

```powershell
# En Windows, Tkinter viene con Python
# Si falta, reinstala Python marcando "tcl/tk and IDLE"
```

### **Error: "No module named 'pyperclip'"**

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### **Problema: La ventana no aparece centrada**

Esto es normal en algunas configuraciones. La funcionalidad no se ve afectada.

### **Problema: No puedo copiar al portapapeles**

En algunos sistemas, pyperclip necesita xclip o xsel. En Windows normalmente funciona sin problemas.

---

## 🎨 Personalización

### **Cambiar el tamaño de la ventana**

Edita `gestor/gui.py`:

```python
# En LoginWindow.__init__
self.root.geometry("450x350")  # Cambiar estas dimensiones

# En MainWindow.__init__
self.root.geometry("900x600")  # Cambiar estas dimensiones
```

### **Cambiar el archivo de bóveda por defecto**

Edita `gestor/gui.py`:

```python
# En LoginWindow.__init__
self.vault_path = tk.StringVar(value="mi_boveda.json")  # Cambiar nombre
```

### **Cambiar longitud de contraseñas generadas**

Edita `gestor/gui.py`, función `generate_password()`:

```python
pwd = "".join(secrets.choice(alphabet) for _ in range(20))  # El generador usa longitud 20
```

El generador actual crea contraseñas de 20 caracteres; este ejemplo no implica que la longitud se
configure desde la interfaz.

---

## 🚀 Próximos Pasos

1. **Prueba la interfaz:**
   ```powershell
   .\.venv\Scripts\python.exe main_gui.py
   ```

2. **Añade algunas contraseñas de prueba**

3. **Explora todas las funciones:**
   - Buscar
   - Copiar
   - Editar
   - Cambiar contraseña maestra

4. **Lee el README** (`README.md`), en especial «Modelo criptográfico», para entender cómo funciona internamente

---

## 💡 Tips Útiles

- **Backup:** Copia `vault.json` regularmente y guarda la copia en un lugar seguro.
- **Contraseña maestra:** La aplicación exige un mínimo de 8 caracteres al crearla o cambiarla. Para mayor seguridad, elige una frase larga y única que no uses en otros servicios.
- **Genera contraseñas:** Usa el botón 🎲 para contraseñas seguras
- **Notas útiles:** Guarda tokens 2FA, respuestas secretas, etc.
- **Búsqueda rápida:** Escribe mientras estás en la ventana principal

La aplicación guarda las bóvedas nuevas en formato versión 2. Al abrir una bóveda antigua de versión
1, la actualiza automáticamente a versión 2. Conserva una copia de respaldo antes de actualizar la
aplicación y no compartas el archivo de bóveda sin protegerlo.

---

## 🎉 ¡Disfruta tu Gestor Seguro con Interfaz Gráfica!

Ahora puedes gestionar tus contraseñas de forma visual, segura y cómoda.

**¿Preguntas o problemas?** Revisa «Modelo criptográfico» en `README.md` para entender cómo funciona internamente.
