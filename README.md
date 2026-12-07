# Integrantes

- Harold Andrés Galvis: Lider del grupo, quien se encargó de hacer casi toda la lógica de las excepciones.
- Nicolás Antonio Arboleda: Quien hizo el diagrama de clases de el funcionamiento de la herencia en las excepciones.
- Diego Alejandro Tamayo: El encargado de documentar tanto el código como el readme que estás leyendo.
- Emmanuel Gómez Madrid: El encargado de testear el funcionamiento del proyecto, integrar la parte de cada uno de los miembros anteriores y conectarlo con GitHub.

----

# Sistema Bancario

Proyecto de una API REST para administrar cuentas bancarias y realizar transferencias entre ellas. Está construido con Django y Django REST Framework; aplica reglas de negocio para validar saldos, límites de transferencia y alertas de fraude.

## Tecnologías

- Python
- Django
- Django REST Framework
- SQLite

Las dependencias están declaradas en `requirements.txt`.

## Estructura principal

- `config/`: configuración y rutas generales del proyecto Django.
- `sistema_bancario/`: modelos, serializadores, vistas, servicios y reglas de negocio de la API.
- `manage.py`: utilidad de administración de Django.
- `db.sqlite3`: base de datos SQLite utilizada en desarrollo.

## Funcionalidades y rutas

La API tiene como prefijo `/api/sistema_bancario/` e incluye:

- **Cuentas** (`/cuentas/`): crear y listar cuentas; consultar una cuenta por su identificador y actualizar sus datos permitidos. El saldo no se modifica directamente mediante `PATCH`.
- **Transferencias** (`/transferencias/`): ejecutar una transferencia entre dos cuentas.
- **Historial** (`/historial/`): consultar la lista y el detalle de transferencias registradas.

Una transferencia recibe `cuenta_origen`, `cuenta_destino` y `monto`. También puede recibir `sospechosa` para simular una alerta de fraude. El sistema verifica que las cuentas existan, que sean distintas, que el monto sea válido, que no supere el límite operativo y que haya fondos suficientes. Si la operación es válida, actualiza ambos saldos y registra la transferencia.

Los errores de negocio se responden con códigos HTTP diferenciados: `400` para restricciones o cuentas inexistentes, `403` para alertas de fraude y `422` para fondos insuficientes.

## Manejo de errores (cómo funciona)

Todo error de negocio sigue el mismo camino:

1. `servicios.py` revisa las reglas y, si una falla, hace `raise` de una excepción de `exceptions.py` (no conoce HTTP).
2. Django REST Framework captura la excepción antes de que llegue al usuario.
3. `settings.py` tiene `REST_FRAMEWORK["EXCEPTION_HANDLER"]` apuntando a `handlers.manejador_excepciones`.
4. Ese manejador pide a DRF la respuesta estándar (que usa el `status_code` y el `detail` de la excepción) y le agrega el campo `code`. Si el error es de validación de datos, además lo envuelve en el mismo formato y deja el detalle de cada campo dentro de `errores`.
5. El cliente recibe un JSON uniforme: **todos los errores traen `detail` y `code`.**

Jerarquía de excepciones (herencia):

| Excepción | Hereda de | HTTP | `code` |
|---|---|---|---|
| `CoreBancarioException` | `APIException` | 400 | `error_core_bancario` |
| `RestriccionTransaccionalException` | `CoreBancarioException` | 400 | `restriccion_transaccional` |
| `AlertaFraudeException` | `CoreBancarioException` | 403 | `alerta_fraude_activa` |
| `FondosInsuficientesException` | `CoreBancarioException` | 422 | `fondos_insuficientes` |

Formato de las respuestas (ejemplos reales obtenidos al probar la API):

```json
// 200 - transferencia exitosa
{"mensaje": "Transferencia ejecutada con éxito.",
 "transferencia": {"id": 1, "cuenta_origen": "111", "cuenta_destino": "222", "monto": "10000.00", "creada_en": "..."},
 "saldo_origen": "40000.00"}

// 422 - fondos insuficientes
{"detail": "La cuenta no posee saldo disponible para completar la transferencia.", "code": "fondos_insuficientes"}

// 403 - alerta de fraude
{"detail": "IP no reconocida en el dispositivo del usuario.", "code": "alerta_fraude_activa"}

// 400 - misma cuenta / límite superado
{"detail": "La cuenta de origen y la de destino no pueden ser la misma.", "code": "restriccion_transaccional"}

// 400 - cuenta inexistente
{"detail": "La cuenta de destino '999' no existe.", "code": "error_core_bancario"}

// 400 - dato mal escrito (error de validación del serializer)
{"detail": "Los datos enviados no son válidos.", "code": "datos_invalidos",
 "errores": {"monto": ["A valid number is required."]}}

// 400 - JSON mal escrito
{"detail": "JSON parse error - ...", "code": "parse_error"}

// 405 - método no permitido (ej: GET en /transferencias/)
{"detail": "Method \"GET\" not allowed.", "code": "method_not_allowed"}

// 404 - algo no encontrado (ej: GET /cuentas/9999/)
{"detail": "No Cuenta matches the given query.", "code": "not_found"}
```

Resumen de los `code` que puede recibir el cliente:

| `code` | HTTP | Cuándo ocurre |
|---|---|---|
| `error_core_bancario` | 400 | Error general del banco (ej: cuenta inexistente) |
| `restriccion_transaccional` | 400 | Misma cuenta o límite superado |
| `alerta_fraude_activa` | 403 | Cuenta con alerta o dispositivo sospechoso |
| `fondos_insuficientes` | 422 | El saldo no alcanza |
| `datos_invalidos` | 400 | Datos faltantes o mal escritos (viene con `errores`) |
| `parse_error` | 400 | El JSON enviado está mal escrito |
| `method_not_allowed` | 405 | Método HTTP no permitido en esa ruta |
| `not_found` | 404 | El recurso no existe |

Nota: los mensajes que genera DRF por sí mismo (por ejemplo "This field is required.") salen en inglés porque `LANGUAGE_CODE` está en `en-us`. El `code` y los mensajes propios del banco sí están en español.

Orden en que se revisan las reglas: cuentas distintas, cuentas existentes, fraude (403), límite (400) y fondos (422). Por eso el fraude tiene prioridad sobre la falta de fondos.

## Polimorfismo y ventajas de la arquitectura

**Polimorfismo:** todas las excepciones hijas se manejan con el mismo código, pero cada una produce un resultado distinto porque cada clase redefine sus propios `status_code`, `default_detail` y `default_code`. DRF solo lee `exc.status_code` y `exc.detail` sin preguntar de qué tipo es.

**Ventajas:**

- Las vistas quedan limpias: no tienen `try/except` ni arman errores.
- Un único lugar (`handlers.py`) define el formato de todos los errores.
- Agregar un error nuevo es crear una clase de pocas líneas; no se modifica el manejador ni las vistas.
- La lógica de negocio no depende de HTTP, así que es más fácil de probar y de reutilizar.
- Los clientes distinguen el error por `code`, sin leer el texto.

Esta sección resume la explicación técnica y la guía para sustentar el proyecto. Las excepciones siguen un flujo común y polimórfico desde el servicio hasta el manejador global de DRF.

## Instalación y ejecución

Desde la carpeta del proyecto, en Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

El servidor de desarrollo queda disponible en `http://127.0.0.1:8000/`.

## Pruebas

Para ejecutar las pruebas del proyecto:

```powershell
python manage.py test
```

Hay 15 pruebas. Cubren:

- **Transferencia válida:** actualiza ambos saldos y crea el registro en el historial. También el caso límite de transferir justo el tope o todo el saldo.
- **Transferencias inválidas:** fondos insuficientes (422), alerta de fraude por dispositivo o por cuenta marcada (403), límite superado (400), misma cuenta (400), cuenta inexistente (400), monto inválido (400) y datos faltantes (400).
- **Formato uniforme de error:** una prueba revisa que todos los errores traigan `detail` y `code`; otras revisan JSON mal escrito (400), método no permitido (405) y cuenta no encontrada (404).
- **Manejador global:** un error desconocido no se toca (devuelve `None`).
- **Prioridad de reglas:** el fraude se revisa antes que los fondos.
- **Seguridad:** el saldo no se puede cambiar por `PATCH`.
- **Historial** de transferencias.
- **Jerarquía de excepciones:** herencia, códigos HTTP y mensajes por defecto o personalizados.