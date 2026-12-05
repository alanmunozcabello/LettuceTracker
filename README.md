# LettuceTracker
Proyecto de curso Diseño de Software

Integrantes:

## Instrucciones

### Instalación

**En Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**En Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
*(Si PowerShell bloquea la activación por política de scripts, ejecuta primero: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`)*

### Ejecutar la API

Desde la carpeta raíz del proyecto:

```bash
uvicorn src.app:app --reload
```

O en Windows sin activar el entorno:
```powershell
.\.venv\Scripts\uvicorn.exe src.app:app --reload
```

La API estará disponible en `http://127.0.0.1:8000`.

### Ejecutar las pruebas

**Linux / macOS:**
```bash
python3 -m pytest -q
```

**Windows:**
```powershell
pytest -q
# o directamente:
.\.venv\Scripts\pytest.exe -q
```

La documentación interactiva está disponible en `http://127.0.0.1:8000/docs`.

### Login provisional

El formulario está disponible en `http://127.0.0.1:8000/static/html/login.html`.
El endpoint `POST /api/v1/auth/login` valida el correo y la contraseña contra la tabla de usuarios en SQLite. Esta versión es únicamente para el avance del
proyecto: las contraseñas se almacenan y comparan en texto plano, no se crean
sesiones persistentes, y esta implementación debe reemplazarse antes de usar
el sistema en producción.

El login crea un JWT con una duración máxima de 4 horas en una cookie
`HttpOnly`. Las interfaces de dashboard, feedback y matrículas validan la
sesión en el servidor y no se almacenan en la caché del navegador. Al cerrar
sesión se revoca el identificador del JWT en SQLite, por lo que tampoco puede
reutilizarse una copia del token; las demás pestañas reciben el aviso de cierre
y la navegación atrás vuelve a validar la sesión.

La clave de firma se configura con `LETTUCE_JWT_SECRET`; el valor incluido en
el código es solo para desarrollo local. En producción con HTTPS, define
`LETTUCE_COOKIE_SECURE=true` para que la cookie solo viaje por conexiones
cifradas. En desarrollo local por HTTP el valor predeterminado es `false`.

### Administración de proyectos y usuarios (MD0008)

Copia `.env.example` a `.env` en la raíz del repositorio. En
`LETTUCE_ADMIN_IDS`, indica los IDs de las cuentas administradoras existentes,
separados por comas. En `LETTUCE_JWT_SECRET`, coloca una clave propia que puedes
generar con `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

La API carga el archivo al iniciar. Las variables ya exportadas en la terminal
tienen prioridad. Reinicia Uvicorn después de editar el archivo.

Inicia sesión con una de las cuentas autorizadas para usar las operaciones
de proyectos, matrículas y membresías. Si la variable está vacía, ninguna
cuenta tiene acceso administrativo. Los roles asignados dentro de un proyecto
son independientes del acceso administrativo.

### Persistencia SQLite y MD0002

Al iniciar la API se crea `src/data/lettuce_tracker.sqlite3` con el
módulo `sqlite3` de Python. Si existen archivos JSON de una versión
anterior, se importan una sola vez, en una transacción. Los archivos quedan
disponibles como respaldo. Las operaciones posteriores se guardan en SQLite.

Las consultas envían los valores por separado mediante parámetros `?`.
Las tablas y columnas se limitan a las definidas por el esquema. La validación
de tipos y formatos sigue en los esquemas de la API.
