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