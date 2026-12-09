# Activar cuentas en tu página actual

La actualización usa Supabase Auth (cuentas) y PostgreSQL (datos persistentes con aislamiento RLS). No tiene cuentas ni contraseñas locales. No necesitas instalar programas en tu computadora. Necesitas una cuenta GitHub, tu aplicación Streamlit existente y un proyecto Supabase bajo tu control.

**Antes de cambiar la página pública:** exporta tus datos actuales a Excel. La nueva versión no utiliza la base SQLite compartida. No asigna automáticamente registros antiguos a un usuario. La importación/migración del historial requiere un paso separado con un propietario definido. El Excel anterior sirve de respaldo consultable, no se importa automáticamente.

## 1. Crear el servicio de cuentas

1. Abre https://supabase.com/dashboard y crea una cuenta o inicia sesión.
2. Crea un proyecto, por ejemplo `excel-inteligente`. Puedes usar el plan gratuito según sus límites actuales. Guarda la contraseña de la base de datos en tu administrador de contraseñas; no se pega en la app ni en el chat.
3. Espera a que el proyecto esté listo.
4. Abre **SQL Editor → New query**, pega TODO el archivo `supabase/setup.sql` y pulsa **Run**. El script crea una tabla nueva con políticas RLS para que cada usuario acceda únicamente a su fila. No desactives RLS.
5. En **Project Settings → API / API Keys** (los nombres pueden variar), copia la **Project URL** y la clave **publishable** (`sb_publishable_...`). También se admite la clave antigua **anon**. Nunca uses la clave **secret/service_role**: el código la rechaza.

## 2. Configurar el correo

En **Authentication**:

1. En **Providers / Sign In → Email**, habilita correo/contraseña y **Confirm email**. Activa el registro de nuevos usuarios. Configura un mínimo de 12 caracteres si el panel lo permite.
2. En **URL Configuration**, establece **Site URL** a la URL EXACTA de tu página `.streamlit.app`. No adivines esa dirección: cópiala de tu navegador. Añade la misma URL a los destinos de redirección permitidos si se solicita.
3. En **Email Templates → Reset Password**, incluye el código de recuperación en el cuerpo de la plantilla:

   ```html
   <h2>Recupera tu acceso a Excel Inteligente</h2>
   <p>Tu código es: <strong>{{ .Token }}</strong></p>
   <p>Vuelve a la aplicación, abre Recuperar acceso y escribe este código.</p>
   ```

   Conserva el enlace normal de confirmación en la plantilla **Confirm signup**. El usuario confirma su correo y luego vuelve a iniciar sesión. La recuperación usa el código, no necesita una ruta ni leer tokens de la URL.
4. El envío integrado de Supabase tiene límites y restricciones para destinatarios; puede servir solo para pruebas autorizadas del proyecto. Para registrar personas ajenas al equipo configura **SMTP propio** en Supabase y verifica el dominio/remitente. Revisa las condiciones del proveedor: no se promete correo ilimitado gratuito. Comprueba confirmación y recuperación antes de invitar a usuarios reales.

## 3. Conectar Streamlit sin publicar claves en GitHub

En tu app de Streamlit Community Cloud: **Manage app → Settings → Secrets** (según versión, menú de la app → Settings).

Pega este TOML reemplazando los valores:

```toml
SUPABASE_URL = "https://TU-PROYECTO.supabase.co"
SUPABASE_PUBLISHABLE_KEY = "sb_publishable_TU_CLAVE_PUBLICA"
```

Pulsa **Save**. No subas un archivo `secrets.toml` a GitHub ni envíes contraseñas o claves administrativas por chat.

## 4. Actualizar los archivos de GitHub

Reemplaza `app.py`, `requirements.txt` y el contenido de la carpeta `excel_inteligente` con esta versión. Incluye `.streamlit/config.toml` para usar un tema legible. Los documentos y pruebas también se pueden subir. No subas el ZIP entero ni un SQLite con datos reales. Mantén `app.py` en la raíz del repositorio.

Streamlit normalmente vuelve a desplegar al guardar cambios en la rama configurada. Si no lo hace, usa **Reboot app** después de configurar Supabase. Es mejor comprobar primero la actualización con una app/una rama de prueba. Sin Secrets la versión nueva muestra una pantalla de preparación: no muestra datos compartidos ni permite acceso anónimo.

## 5. Comprobar antes de dar acceso

1. Crea una cuenta A y confirma el correo. Inicia sesión y agrega un producto con nombre reconocible.
2. Abre el mismo enlace en una ventana privada, crea una cuenta B distinta y confirma el correo. B debe empezar vacía, sin productos ni exportaciones de A.
3. Cierra sesión en A. No debe quedar ninguna tabla ni formulario de su negocio visible. Entra con B y verifica otra vez.
4. En otro dispositivo, entra con A: aparecerá su producto. Pulsa **Actualizar mis datos** para ver cambios de otro dispositivo.
5. Prueba contraseña incorrecta, recuperación por código y cierre de sesión. No publiques tokens ni contraseñas en capturas.
6. En **Supabase → Table Editor**, confirma que RLS está habilitado para `businesses`. Ejecuta la prueba automatizada de integración con dos cuentas desechables si dispones de Python (ver README).
7. Exporta el Excel de cada cuenta y comprueba que contiene solo sus registros.

## Funcionamiento y límites

- Una cuenta = un negocio independiente. No incluye equipos de empleados con cuentas distintas dentro del mismo negocio ni roles de administrador.
- Mismo correo desde distintos dispositivos = mismos datos. Correos diferentes = negocios separados.
- Los datos viven en Supabase, no en el disco temporal de Streamlit; sobreviven a reinicios de Streamlit mientras el proyecto de Supabase se conserve. Los planes gratuitos pueden pausar proyectos o limitar recursos. Exporta respaldos con regularidad.
- No hay sesiones persistentes en cookies: al perder la sesión de Streamlit o abrir una nueva puede solicitar iniciar sesión otra vez. El token se renueva durante el uso. No se guardan contraseñas en la app.
- El cierre de sesión limpia los formularios y el estado del navegador de la app, y revoca el refresh token de esa sesión. Como en Supabase, un access token ya emitido puede seguir siendo válido hasta vencer. Utiliza siempre HTTPS y no compartas tokens.
- No hay caché global de datos. Se usan el JWT del usuario y RLS en cada operación. Exportaciones, ejemplos y CRUD pertenecen a la cuenta activa.
- La revisión de cada documento evita que dos dispositivos sobrescriban cambios silenciosamente. Si aparece conflicto, pulsa Actualizar, revisa los registros y vuelve a ingresar tu cambio.
- Cada negocio se guarda como un documento JSONB: adecuado para esta primera etapa y negocios pequeños, no diseñado para volúmenes grandes ni análisis SQL de transacciones. Las reglas de cálculo se validan en Python; RLS asegura el aislamiento incluso ante peticiones directas. Un usuario puede modificar sus propios datos por API, no los de otro.
- Esta entrega no verifica identidad legal, no integra SRI ni cobra pagos. La recuperación depende de la configuración del correo y los límites de Supabase.
