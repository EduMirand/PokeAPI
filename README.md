# Pokédex con autenticación

Aplicación web desarrollada con **FastAPI**, **SQLAlchemy**, **SQLite**, HTML, CSS y JavaScript. Permite crear una cuenta, iniciar sesión y consultar información de Pokémon obtenida en tiempo real de [PokéAPI](https://pokeapi.co/).

## Contenido

- [Qué hace el sistema](#qué-hace-el-sistema)
- [Arquitectura](#arquitectura)
- [Requisitos](#requisitos)
- [Instalación y ejecución](#instalación-y-ejecución)
- [Uso de la aplicación](#uso-de-la-aplicación)
- [Flujos internos](#flujos-internos)
- [API REST](#api-rest)
- [Configuración](#configuración)
- [Base de datos](#base-de-datos)
- [Pruebas](#pruebas)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Solución de problemas](#solución-de-problemas)

## Qué hace el sistema

El sistema ofrece dos áreas principales:

1. **Autenticación**
   - Registro de usuarios.
   - Validación de correo y contraseña.
   - Inicio de sesión con JWT.
   - Consulta del usuario autenticado.
   - Cierre de sesión.

2. **Pokédex**
   - Búsqueda por nombre parcial o número.
   - Paginación de resultados.
   - Tarjetas con imagen, número, nombre y tipos.
   - Ventana con altura, peso, experiencia, habilidades y estadísticas.

Las páginas web están conectadas al backend FastAPI y se sirven desde el mismo servidor, por lo que no requiere configurar CORS.

## Arquitectura

```mermaid
flowchart LR
    U[Usuario] --> F[Frontend HTML, CSS y JavaScript]
    F -->|HTTP fetch| A[FastAPI]
    A -->|JWT y SQLAlchemy| D[(SQLite app.db)]
    A -->|httpx| P[PokéAPI]
```

La petición sigue este orden:

1. El navegador carga `index.html` o `dashboard.html`.
2. JavaScript envía peticiones al backend mediante `fetch`.
3. FastAPI valida los datos y protege las rutas mediante un token JWT.
4. Los datos de usuarios se almacenan en SQLite.
5. Las rutas de Pokémon consultan PokéAPI.
6. Los detalles y el índice de Pokémon se conservan temporalmente en memoria para evitar consultas repetidas.

## Requisitos

- Windows 10 u 11.
- Python 3.10 o superior.
- Conexión a Internet para consultar PokéAPI.
- Navegador moderno: Chrome, Edge o Firefox.

Comprueba Python desde PowerShell:

```powershell
python --version
```

## Instalación y ejecución

### 1. Abrir el proyecto

```powershell
cd "C:\Users\eduar\Desktop\UJAP\7mo_semestre\lenguaje de programcion\pokeapp"
```

### 2. Crear el entorno virtual

```powershell
cd backend
python -m venv .venv
```

### 3. Activar el entorno virtual

```powershell
.\.venv\Scripts\Activate.ps1
```

Si PowerShell impide la activación, permite temporalmente scripts para la terminal actual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 4. Instalar dependencias

```powershell
python -m pip install -r requirements.txt
```

### 5. Iniciar el servidor

```powershell
python -m uvicorn app.main:app --reload
```

Deja esta terminal abierta mientras uses la aplicación.

### 6. Abrir el sistema

- Aplicación: http://127.0.0.1:8000
- Documentación Swagger: http://127.0.0.1:8000/docs
- Comprobación de estado: http://127.0.0.1:8000/api/health

La respuesta esperada de `/api/health` es:

```json
{
  "status": "ok"
}
```

## Uso de la aplicación

### Crear una cuenta

1. Abre http://127.0.0.1:8000.
2. Selecciona **Crear cuenta**.
3. Completa nombre, apellido y correo.
4. La contraseña debe tener al menos 8 caracteres e incluir letras y números.
5. Confirma la contraseña y selecciona **Crear cuenta**.

### Iniciar sesión

1. Selecciona **Iniciar sesión**.
2. Introduce el correo utilizado al registrarte.
3. Introduce la contraseña.
4. La sesión será almacenada en `localStorage` del navegador.

### Buscar Pokémon

En el dashboard puedes buscar:

- Por nombre parcial: `char`.
- Por nombre completo: `pikachu`.
- Por número: `25`.

La búsqueda se realiza automáticamente después de 300 milisegundos de dejar de escribir.

### Ver detalles

Haz clic sobre una tarjeta para abrir una ventana con:

- Imagen oficial.
- Tipos.
- Altura.
- Peso.
- Experiencia base.
- Habilidades.
- PS, ataque, defensa y velocidad.

### Cerrar sesión

Selecciona **Cerrar sesión** en la esquina superior derecha. El token y los datos del usuario se eliminan del navegador.

## Flujos internos

### Registro

```text
Formulario
  -> validación JavaScript
  -> POST /api/auth/register
  -> validación Pydantic
  -> búsqueda de correo existente
  -> cifrado bcrypt
  -> INSERT en SQLite
  -> respuesta del usuario sin contraseña
```

### Inicio de sesión

```text
Formulario
  -> POST /api/auth/login
  -> normalización del correo
  -> búsqueda del usuario
  -> comparación bcrypt
  -> creación de JWT
  -> almacenamiento del token en localStorage
  -> redirección al dashboard
```

### Acceso a rutas protegidas

Después del inicio de sesión, JavaScript envía el token en esta cabecera:

```http
Authorization: Bearer <token>
```

FastAPI verifica:

1. Que exista el token.
2. Que tenga una firma válida.
3. Que no haya expirado.
4. Que corresponda a un usuario existente.

Si el token no es válido, la API responde `401` y el frontend elimina la sesión y devuelve al usuario a la página de inicio.

### Consulta de Pokémon

La API descarga una vez una lista liviana de hasta 2000 Pokémon y la guarda en memoria. Para cada búsqueda:

- Filtra por coincidencia parcial del nombre.
- Permite buscar por número exacto.
- Calcula cuántas páginas existen.
- Descarga los detalles de cada Pokémon del bloque solicitado.
- Conserva los detalles también en memoria.

Ejemplo: `q=char&page=1` busca nombres que contengan `char`. Con `q=25` busca el Pokémon cuyo identificador sea 25.

## API REST

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| `GET` | `/api/health` | Público | Comprueba que el servidor funciona |
| `POST` | `/api/auth/register` | Público | Crea una cuenta |
| `POST` | `/api/auth/login` | Público | Devuelve JWT y datos del usuario |
| `GET` | `/api/auth/me` | JWT | Devuelve el usuario autenticado |
| `GET` | `/api/pokemon?q=&page=` | JWT | Lista o busca Pokémon paginados |
| `GET` | `/api/pokemon/{nombre}` | JWT | Devuelve el detalle de un Pokémon |

### Registrar

```http
POST /api/auth/register
Content-Type: application/json

{
  "first_name": "Ash",
  "last_name": "Ketchum",
  "email": "ash@example.com",
  "password": "pikachu123",
  "confirm_password": "pikachu123"
}
```

### Iniciar sesión

```http
POST /api/auth/login
Content-Type: application/json

{
  "email": "ash@example.com",
  "password": "pikachu123"
}
```

### Buscar Pokémon

```http
GET /api/pokemon?q=pika&page=1
Authorization: Bearer <token>
```

Respuesta simplificada:

```json
{
  "total": 1,
  "page": 1,
  "page_size": 12,
  "pages": 1,
  "results": [
    {
      "id": 25,
      "name": "pikachu",
      "types": ["electric"]
    }
  ]
}
```

### Códigos HTTP relevantes

| Código | Significado |
|---|---|
| `200` | Operación realizada correctamente |
| `201` | Usuario creado |
| `401` | Credenciales o sesión inválidas |
| `404` | Pokémon no encontrado |
| `409` | El correo ya está registrado |
| `422` | Datos enviados con formato o validación incorrectos |
| `502` | PokéAPI no pudo ser consultada |

## Configuración

La configuración predeterminada se encuentra en `backend/app/config.py`.

| Variable | Valor predeterminado | Uso |
|---|---|---|
| `SECRET_KEY` | Clave de desarrollo no segura | Firma y verifica los JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Duración de la sesión |
| `DATABASE_URL` | `sqlite:///./app.db` | Ruta o motor de la base de datos |

Ejemplo en PowerShell:

```powershell
$env:SECRET_KEY="una-clave-larga-aleatoria"
$env:ACCESS_TOKEN_EXPIRE_MINUTES="120"
$env:DATABASE_URL="sqlite:///./app.db"
python -m uvicorn app.main:app --reload
```

En producción debe cambiarse siempre `SECRET_KEY`.

## Base de datos

La conexión predeterminada usa SQLite y crea el archivo `backend/app.db`.

Tabla `users`:

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | entero | Identificador primario |
| `first_name` | texto | Nombre |
| `last_name` | texto | Apellido |
| `email` | texto único | Correo normalizado |
| `hashed_password` | texto | Contraseña cifrada, nunca se guarda en texto plano |
| `created_at` | fecha/hora | Fecha de creación |

Las tablas se crean automáticamente al iniciar FastAPI mediante `Base.metadata.create_all`.

## Pruebas

Desde `backend`, con el entorno activo:

```powershell
python -m pytest -q
```

Las pruebas cubren registro, contraseña débil, correo duplicado, inicio de sesión, rutas protegidas, usuario actual, búsqueda, paginación, detalle, PokéAPI simulada y servicio del frontend.

Durante las pruebas se usa una base SQLite independiente llamada `test.db`.

## Estructura del proyecto

```text
pokeapp/
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py          # Configura FastAPI y archivos estáticos
│   │   ├── config.py        # Variables de configuración
│   │   ├── database.py      # Motor, sesión y base SQLAlchemy
│   │   ├── models.py        # Modelo de usuarios
│   │   ├── schemas.py       # Validación de entradas y respuestas
│   │   ├── security.py      # bcrypt y JWT
│   │   ├── deps.py          # Usuario actual y cliente HTTP
│   │   ├── pokeapi.py       # Cliente y caché de PokéAPI
│   │   └── routers/
│   │       ├── auth.py      # Registro, login y usuario actual
│   │       └── pokemon.py   # Listado y detalle
│   └── tests/
│       └── test_api.py
└── frontend/
    ├── index.html           # Login y registro
    ├── dashboard.html       # Pokédex
    ├── css/styles.css
    └── js/
        ├── api.js           # Cliente HTTP y sesión
        ├── auth.js          # Interacción de autenticación
        └── dashboard.js     # Búsqueda y modal
```

## Solución de problemas

### `python` no se reconoce

Instala Python y marca la opción **Add Python to PATH**, luego abre una terminal nueva.

### `No module named uvicorn`

Asegúrate de estar dentro de `backend`, tener activado `.venv` y haber ejecutado:

```powershell
python -m pip install -r requirements.txt
```

### No carga la página

Comprueba que el servidor sigue ejecutándose y prueba:

```text
http://127.0.0.1:8000/api/health
```

### Error al consultar Pokémon

Comprueba tu conexión a Internet. El servidor necesita acceso a `https://pokeapi.co`.
