# Despliegue en Vercel

Dos proyectos de Vercel apuntando al mismo repositorio, más una base PostgreSQL en la nube (por ejemplo Neon).
El módulo OCR no se despliega todavía (esta rama parte de `main`, que no lo incluye).

## 1. Base de datos

1. Crear una base PostgreSQL en Neon (desde el Marketplace de Vercel o en neon.tech) y copiar su cadena de conexión `DATABASE_URL`.
2. Desde la PC, con la variable apuntando a esa base, crear las tablas, los datos iniciales y el superusuario:

```powershell
cd backend
$env:DATABASE_URL = "<cadena de Neon>"; $env:SEED_DEFAULT_PASSWORD = "<contraseña inicial>"
..\venv\Scripts\python.exe manage.py migrate
..\venv\Scripts\python.exe manage.py seed_data
..\venv\Scripts\python.exe manage.py createsuperuser
```

Cerrar esa terminal al terminar, para no apuntar por error a la base de la nube.

## 2. Proyecto backend (Django)

- Root Directory: `backend`. Vercel detecta `manage.py`, usa `config.wsgi.application` y ejecuta `collectstatic` solo.
- Python fijado en `backend/.python-version`.
- Variables de entorno:

| Variable | Valor |
| :--- | :--- |
| `DEBUG` | `False` |
| `SECRET_KEY` | una clave nueva y larga (no la de desarrollo) |
| `DATABASE_URL` | la cadena de Neon |
| `ALLOWED_HOSTS` | `<proyecto-backend>.vercel.app` |
| `CORS_ALLOWED_ORIGINS` | `https://<proyecto-frontend>.vercel.app` |

Las URLs de vista previa de Vercel cambian en cada despliegue; no están en `ALLOWED_HOSTS` y responderán 400.

## 3. Proyecto frontend (React + Vite)

- Root Directory: `frontend`. Vercel detecta Vite (`npm run build`, salida `dist`).
- `frontend/vercel.json` reescribe todas las rutas a `index.html` para que React Router funcione al recargar.
- Variable de entorno: `VITE_API_BASE_URL=https://<proyecto-backend>.vercel.app/api`.

## 4. Después del primer despliegue

- Probar el login y recargar una ruta interna (por ejemplo `/bautismos`).
- Cambiar las contraseñas de los usuarios semilla.
- Cada cambio de modelos exige volver a correr `migrate` contra la base de la nube (paso 1).
