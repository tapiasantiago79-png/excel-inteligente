# Excel Inteligente · Cuentas privadas

Python + Streamlit + openpyxl. Cada usuario se registra con correo/contraseña y administra un negocio independiente. Supabase Auth maneja el acceso; PostgreSQL con RLS separa los datos. No hay acceso anónimo al negocio ni uso de SQLite en la aplicación web actual.

## Activar la actualización en tu página

Sigue **[CONFIGURAR_CUENTAS.md](CONFIGURAR_CUENTAS.md)**: crea Supabase, ejecuta `supabase/setup.sql`, configura correo y añade la URL/clave pública a Secrets de Streamlit. Actualiza los archivos del repositorio después de preparar el servicio. No subas el ZIP en lugar de extraerlo. La entrega no crea ni configura un proyecto Supabase por sí sola.

No hay migración automática de datos compartidos antiguos. Exporta el historial antes de cambiar de versión y acuerda a quién pertenece antes de migrarlo. `storage.py` se conserva solo como utilidad de la versión local anterior; `app.py` no lo importa.

## Uso

1. Crea una cuenta, confirma el correo e inicia sesión.
2. En **Inventario → Productos y existencias**, agrega cualquier producto y stock inicial.
3. En **Ventas**, elige producto, unidades, precio y costo por unidad. La venta descuenta stock.
4. En **Compras y gastos**, registra proveedor, concepto, importe y pago. Una compra no recibe existencias automáticamente: registra una entrada en Inventario.
5. En **Caja diaria**, ingresa apertura, otros movimientos y efectivo contado. No repitas gastos ya registrados.
6. Descarga tu Excel y cierra sesión al usar un equipo compartido. Actualiza para ver cambios de otro dispositivo.

Interfaz en español, instrucciones breves, accesos rápidos, formularios de agregar/editar/eliminar, confirmación antes de borrar, estados vacíos y tema claro con contraste. Las columnas se adaptan al ancho y las tablas permiten desplazamiento horizontal en móviles.

## Desarrollo local

Python 3.10+:

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# Copiar .streamlit/secrets.toml.example a .streamlit/secrets.toml y completar.
python -m streamlit run app.py
```

## Pruebas

```bash
python -m unittest discover -s tests -v
```

Pruebas locales con dobles del servicio: contrato HTTP/JWT, expiración y límite de intentos, CRUD por identidad, exportación, conflicto entre dispositivos, validación de stock, cálculos, interfaz, cierre/cambio de cuenta y bloqueo sin configuración. No sustituyen las políticas RLS de una base de datos real.

Prueba de aislamiento contra Supabase real (requiere `setup.sql` y dos cuentas confirmadas DE PRUEBA; no usa service_role):

```bash
# Configurar por variables de entorno, sin poner secretos en código ni logs:
# SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY,
# RLS_A_EMAIL, RLS_A_PASSWORD, RLS_B_EMAIL, RLS_B_PASSWORD
python -m unittest discover -s tests -p 'integration_*.py' -v
```

Verifica lectura y escritura cruzadas en ambos sentidos con los JWT reales, acceso sin autenticar y consulta sin filtro. No elimina registros. Inicializa documentos vacíos de las cuentas de prueba si faltan. Las pruebas locales pueden ejecutarse sin Supabase, pero esta prueba se omite hasta configurar esas variables. Validar también envío y recuperación de correo y flujos reales en dispositivos antes de dar acceso.

## Cálculos y Excel

- Ingresos = unidades × precio; costo = unidades × costo unitario; ganancia bruta = ingresos − costos. No descuenta compras/gastos.
- Stock = inicial + entradas − salidas − ventas. Se impide saldo negativo por fecha; dentro del día se consideran entradas antes de salidas y ventas. Unidades enteras y dinero en centavos USD.
- Caja esperada = apertura + ventas efectivo + otras entradas − compras/gastos pagados en efectivo − otras salidas. Diferencia = contado − esperado. Un cuadre por día. La apertura se registra manualmente, sin arrastre automático.
- Gastos pagados afectan caja en la fecha registrada. Para pago posterior, usar la fecha de pago. Sin pagos parciales ni fecha de devengo independiente.
- XLSX con seis hojas, tablas/filtros, resumen, formatos USD, fórmulas, paneles inmovilizados y configuración de impresión. Excel/LibreOffice recalcula al abrir; openpyxl no evalúa fórmulas. La exportación no se importa de vuelta en esta versión.

## Organización

- `app.py`: navegación, resumen y formularios.
- `excel_inteligente/auth_ui.py`: pantallas de acceso y sesión.
- `excel_inteligente/cloud.py`: cliente Supabase y persistencia con revisión optimista.
- `excel_inteligente/core.py`: cálculos y validaciones.
- `excel_inteligente/export.py`: XLSX.
- `excel_inteligente/sample.py`: ejemplos por cuenta.
- `supabase/setup.sql`: tabla y políticas RLS.
- `tests/`: pruebas unitarias, de interfaz y de integración opcional.

No incluye equipos/roles, eliminación de cuenta desde la UI ni migración automática. Borrar una cuenta desde Supabase requiere administración; la tabla elimina su negocio por cascada. No hay SRI, pagos ni servicios de IA.
