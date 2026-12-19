# Documentación de las APIs del backend

Este documento explica cómo se comunica el frontend con el backend de la Pokédex, qué rutas existen, qué datos reciben y devuelven, y cómo se protegen las solicitudes.

## 1. Tecnologías y dirección base

El backend está construido con:

- **FastAPI** para definir las rutas HTTP y validar solicitudes.
- **Pydantic** para validar y serializar los datos.
- **SQLAlchemy** para acceder a la base de datos.
- **SQLite** como base de datos predeterminada para los usuarios.
- **bcrypt** para guardar contraseñas de forma cifrada.
- **JWT** para autenticar las solicitudes.
- **httpx** para consultar PokéAPI.

Al ejecutar el servidor localmente, la dirección base es:

```text
http://127.0.0.1:8000
```

La interfaz interactiva de FastAPI está disponible en:

```text
http://127.0.0.1:8000/docs
```

## 2. Qué es una API en este sistema

Una API es la interfaz que permite que el frontend solicite datos y acciones al backend mediante HTTP.

Por ejemplo:

```text
Frontend -- POST /api/auth/login --> Backend
Frontend <-- token JWT y usuario -- Backend
```

El frontend envía y recibe datos normalmente en formato JSON. Las rutas de autenticación registran usuarios y validan sesiones; las rutas de Pokémon consultan PokéAPI y requieren una sesión válida.

## 3. Resumen de rutas

| Método | Ruta | Requiere token | Función |
|---|---|---:|---|
| `GET` | `/api/health` | No | Comprueba que el backend está activo |
| `POST` | `/api/auth/register` | No | Registra un usuario |
| `POST` | `/api/auth/login` | No | Verifica credenciales y entrega un token |
| `GET` | `/api/auth/me` | Sí | Devuelve los datos del usuario autenticado |
| `GET` | `/api/pokemon?q=&region=&page=` | Sí | Busca, filtra por región y pagina Pokémon |
| `GET` | `/api/pokemon/{name}` | Sí | Consulta el detalle de un Pokémon |

Las rutas usan prefijos para organizarse:

- `/api/auth`: autenticación.
- `/api/pokemon`: consultas de Pokémon.

## 4. Autenticación con JWT

### Cómo funciona

1. El usuario envía su correo y contraseña a `/api/auth/login`.
2. El backend busca el correo y compara la contraseña con el hash guardado.
3. Si son válidos, crea un JWT firmado.
4. El frontend conserva el token en el navegador.
5. Para llamar a una ruta protegida, el frontend envía el token en el encabezado `Authorization`.

Formato del encabezado:

```http
Authorization: Bearer <token>
```

El token incluye el identificador del usuario y una fecha de expiración. Por defecto vence después de 60 minutos. El backend comprueba su firma y expiración en cada ruta protegida; también confirma que el usuario siga existiendo.

El token se firma con `SECRET_KEY` (cargada desde `.env` o variables de entorno; debe tener al menos 32 caracteres).

### Respuesta cuando falta o no es válido

Las rutas protegidas responden con HTTP `401 Unauthorized` si no se envía un token válido, si expiró o si su usuario ya no existe.

Ejemplo:

```json
{
  "detail": "No autenticado o sesión expirada"
}
```

## 5. Rutas de salud y autenticación

### 5.1 Comprobar el servidor

```http
GET /api/health
```

No requiere autenticación.

Respuesta `200 OK`:

```json
{
  "status": "ok"
}
```

Sirve para verificar que FastAPI arrancó y puede responder. No comprueba que PokéAPI esté disponible.

### 5.2 Registrar un usuario

```http
POST /api/auth/register
Content-Type: application/json
```

Ejemplo de cuerpo:

```json
{
  "first_name": "Ash",
  "last_name": "Ketchum",
  "email": "ash@example.com",
  "password": "pikachu123",
  "confirm_password": "pikachu123"
}
```

Validaciones:

- `first_name` y `last_name` son obligatorios; se quitan espacios de los extremos y deben tener entre 1 y 60 caracteres.
- `email` debe tener formato válido. Se eliminan espacios de los extremos y se convierte a minúsculas.
- `password` debe tener al menos 8 caracteres, sin espacios, incluir mayúscula, minúscula, número y carácter especial, y no superar 72 bytes.
- `confirm_password` debe coincidir con `password`.
- No se permite registrar un correo que ya esté en uso.

Respuesta `201 Created`:

```json
{
  "id": 1,
  "first_name": "Ash",
  "last_name": "Ketchum",
  "email": "ash@example.com"
}
```

La contraseña y su hash nunca se incluyen en la respuesta.

Errores habituales:

| Código | Motivo |
|---|---|
| `409 Conflict` | Ya existe una cuenta con ese correo |
| `422 Unprocessable Entity` | Faltan datos o no pasan una validación |

### 5.3 Iniciar sesión

```http
POST /api/auth/login
Content-Type: application/json
```

Cuerpo:

```json
{
  "email": "ash@example.com",
  "password": "pikachu123"
}
```

El correo se normaliza a minúsculas y se quitan los espacios de los extremos.

Respuesta `200 OK`:

```json
{
  "access_token": "<token-jwt>",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "first_name": "Ash",
    "last_name": "Ketchum",
    "email": "ash@example.com"
  }
}
```

Error `401 Unauthorized` si el correo o la contraseña no son correctos:

```json
{
  "detail": "Correo o contraseña incorrectos"
}
```

El mensaje es el mismo si el correo no existe o si la contraseña falla; de ese modo la respuesta no revela cuál de los dos datos era incorrecto.

### 5.4 Consultar el usuario actual

```http
GET /api/auth/me
Authorization: Bearer <token>
```

Respuesta `200 OK`:

```json
{
  "id": 1,
  "first_name": "Ash",
  "last_name": "Ketchum",
  "email": "ash@example.com"
}
```

Se utiliza para confirmar la identidad asociada al token actual.

## 6. Rutas de Pokémon

Todas las rutas bajo `/api/pokemon` requieren autenticación. La información de Pokémon se obtiene desde PokéAPI; no se guarda en la base de datos de usuarios.

### 6.1 Buscar y listar Pokémon

```http
GET /api/pokemon?q={texto}&region={region}&page={numero}
Authorization: Bearer <token>
```

Parámetros de consulta:

| Parámetro | Predeterminado | Restricciones | Función |
|---|---:|---|---|
| `q` | cadena vacía | Máximo 50 caracteres | Busca por coincidencia parcial del nombre o por número exacto |
| `region` | cadena vacía | Máximo 30 caracteres | Filtra por región o generación (`kanto`, `johto`, ..., `hisui`, `paldea`) |
| `page` | `1` | Debe ser mayor o igual a 1 | Número de página |

Cada página contiene hasta 12 Pokémon.

Ejemplos:

```text
GET /api/pokemon
GET /api/pokemon?q=char
GET /api/pokemon?q=25
GET /api/pokemon?q=pika&page=1
```

La búsqueda no distingue mayúsculas de minúsculas. `q=char` encuentra nombres que contienen `char`; una búsqueda numérica como `q=25` compara el número como identificador exacto.

Respuesta `200 OK`:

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
      "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/25.png",
      "types": ["electric"],
      "height": 0.4,
      "weight": 6.0,
      "base_experience": 112,
      "abilities": ["static", "lightning-rod"],
      "stats": {
        "hp": 35,
        "attack": 55,
        "defense": 40,
        "special-attack": 50,
        "special-defense": 50,
        "speed": 90
      }
    }
  ]
}
```

Los valores de ejemplo ilustran la forma de la respuesta; los datos reales provienen de PokéAPI. Si no hay coincidencias, `results` será una lista vacía y `total` será `0`. Se puede obtener una lista vacía con `200 OK`.

Un número de página inválido, como `page=0`, produce `422 Unprocessable Entity`.

### 6.2 Consultar el detalle de un Pokémon

```http
GET /api/pokemon/{name}
Authorization: Bearer <token>
```

El parámetro `name` acepta el nombre o el identificador numérico. Ejemplos:

```text
GET /api/pokemon/pikachu
GET /api/pokemon/25
```

Respuesta `200 OK`:

```json
{
  "id": 25,
  "name": "pikachu",
  "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/25.png",
  "types": ["electric"],
  "height": 0.4,
  "weight": 6.0,
  "base_experience": 112,
  "abilities": ["static", "lightning-rod"],
  "stats": {
    "hp": 35,
    "attack": 55,
    "defense": 40,
    "special-attack": 50,
    "special-defense": 50,
    "speed": 90
  }
}
```

Un Pokémon inexistente produce `404 Not Found`:

```json
{
  "detail": "No existe el Pokémon «nombre»"
}
```

Si PokéAPI no responde o devuelve un error de red, el backend responde `502 Bad Gateway`:

```json
{
  "detail": "No se pudo consultar PokéAPI. Intenta de nuevo."
}
```

### Campos devueltos en los detalles

| Campo | Descripción |
|---|---|
| `id` | Número de Pokédex |
| `name` | Nombre normalizado por PokéAPI |
| `species_name` | Nombre de la especie base (usado también para formas Mega, Gmax y regionales) |
| `image` | Imagen oficial; usa otra imagen disponible como alternativa |
| `shiny_image` | Imagen oficial/sprite en variante Shiny o `null` |
| `cry_url` | URL del audio de grito (`cries.latest` / `legacy`) o `null` |
| `types` | Lista de tipos, por ejemplo `["electric"]` |
| `height` | Altura en metros; PokéAPI entrega decímetros y el backend divide entre 10 |
| `weight` | Peso en kilogramos; PokéAPI entrega hectogramos y el backend divide entre 10 |
| `base_experience` | Experiencia base o `null` si PokéAPI no la proporciona |
| `abilities` | Lista de nombres de habilidades |
| `hidden_abilities` | Lista de habilidades ocultas |
| `stats` | Estadísticas base indexadas por el nombre de cada estadística |
| `stats_total` | Suma total de las estadísticas base |
| `moves_count` | Cantidad total de movimientos que aprende el Pokémon |
| `description` | Descripción Pokédex exclusivamente en español o `null` |
| `category` | Categoría en español (ej. `Pokémon Ratón`) o `null` |
| `generation` | Generación (ej. `Generación I`) |
| `region` | Región principal o de la forma regional (ej. `Kanto`, `Alola`) |
| `origin_region` | Región de origen de la especie base |
| `form_label` | Etiqueta de forma especial (`Forma Alola`, `Megaevolución`, `Gigamax`, etc.) o `null` |
| `classification` | Clasificación (`Estándar`, `Legendario`, `Mítico`, `Bebé`) |
| `habitat` | Hábitat traducido al español o `null` |
| `egg_groups` | Lista de grupos huevo en español |

## 7. Validación y formato de errores

FastAPI valida automáticamente los parámetros de ruta, los parámetros de consulta y los cuerpos JSON mediante los esquemas Pydantic.

Cuando los datos del cuerpo no son válidos, suele responder `422` con una estructura similar a:

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "password"],
      "msg": "Value error, La contraseña debe tener al menos 8 caracteres",
      "input": "corta1"
    }
  ]
}
```

El contenido exacto de `detail` puede variar según la validación que falló. El frontend convierte estos errores en mensajes junto a los campos correspondientes.

## 8. Cómo se guardan y consultan los datos

### Usuarios

La tabla `users` de SQLite almacena:

- Identificador.
- Nombre y apellido.
- Correo único en minúsculas.
- Hash de contraseña generado con bcrypt.
- Fecha de creación.

La contraseña original no se almacena. Al iniciar sesión, el backend verifica la contraseña contra el hash.

### Pokémon y caché

Los Pokémon se consultan desde PokéAPI. El backend mantiene en memoria:

- El índice de nombres e identificadores descargado durante la primera búsqueda.
- Los detalles ya consultados.

La caché vive mientras el proceso del servidor siga ejecutándose. Reiniciar Uvicorn la borra y la aplicación volverá a consultar PokéAPI cuando la necesite.

## 9. Probar las APIs desde Swagger

1. Inicia el servidor desde la carpeta `backend`:

   ```powershell
   python -m uvicorn app.main:app --reload
   ```

2. Abre http://127.0.0.1:8000/docs.
3. Ejecuta `POST /api/auth/register` con los datos de registro.
4. Ejecuta `POST /api/auth/login` y copia `access_token`.
5. Pulsa **Authorize** en Swagger y escribe:

   ```text
   Bearer <token-copiado>
   ```

6. Ejecuta las rutas protegidas, por ejemplo `GET /api/pokemon?q=pika`.

También se puede usar **Try it out** en cada operación para editar parámetros y cuerpos JSON desde el navegador.

## 10. Códigos HTTP de referencia

| Código | Significado en esta aplicación |
|---:|---|
| `200` | Consulta o inicio de sesión correcto |
| `201` | Usuario registrado correctamente |
| `401` | Falta autenticación o las credenciales/token no son válidos |
| `404` | No existe el Pokémon solicitado |
| `409` | Correo electrónico ya registrado |
| `422` | Entrada inválida o no pasa la validación |
| `502` | Error al comunicarse con PokéAPI |

## 11. Archivos principales del backend

```text
backend/app/
├── main.py           # Crea FastAPI, inicializa recursos y sirve el frontend
├── config.py         # Clave JWT, expiración, URL de base de datos y PokéAPI
├── database.py       # Motor SQLAlchemy y sesiones de base de datos
├── models.py         # Modelo de usuario y tabla users
├── schemas.py        # Esquemas de entrada y salida, validaciones Pydantic
├── security.py       # Hash bcrypt y creación/verificación de JWT
├── deps.py           # Dependencias para autenticar usuarios y obtener httpx
├── pokeapi.py        # Consultas a PokéAPI y caché en memoria
└── routers/
    ├── auth.py       # Registro, inicio de sesión y usuario actual
    └── pokemon.py    # Búsqueda y detalle de Pokémon
```

Los routers declaran las rutas y delegan responsabilidades a los módulos de validación, persistencia, seguridad y acceso a PokéAPI.
