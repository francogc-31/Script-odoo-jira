# Extracción de tickets SMI (Odoo y Jira)

Scripts de línea de comandos para consultar tickets de San Miguel (SMI) en Odoo Helpdesk y Jira Cloud, guardar reportes CSV y comparar ambos sistemas.

## Requisitos

- Windows, macOS o Linux.
- Python **3.11 o superior** (se recomienda una versión de 64 bits).
- Acceso de red a las instancias de Odoo y Jira.
- Credenciales vigentes para ambas APIs.

Los scripts construyen sus rutas a partir de la ubicación del propio archivo, por lo que pueden ejecutarse desde cualquier directorio y no dependen del separador de rutas del sistema operativo.

## Instalación

1. Clona o copia este repositorio.
2. Abre una terminal en la carpeta del proyecto.
3. Crea un entorno virtual:

   ```text
   Windows:     py -m venv .venv
   macOS/Linux: python3 -m venv .venv
   ```

4. Actívalo:

   ```text
   Windows PowerShell: .\.venv\Scripts\Activate.ps1
   Windows CMD:        .venv\Scripts\activate.bat
   macOS/Linux:        source .venv/bin/activate
   ```

   Si PowerShell bloquea la activación, puede usarse directamente el intérprete del entorno (`.venv\Scripts\python.exe`) o habilitar la política de ejecución según las reglas de seguridad de la organización.

5. Instala las dependencias:

   ```bash
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

En Windows, si `python` no está disponible, reemplázalo por `py`. En macOS/Linux, reemplázalo por `python3` cuando corresponda.

## Configuración de credenciales

Crea un archivo `.env` en la raíz del proyecto. No lo subas a Git ni lo compartas:

```env
# Odoo
APIKEY=tu_clave_api_de_odoo
ODOO_USER=tu_email_de_odoo
ODOO_URL=https://tu-servidor-odoo.example.com
ODOO_DB=nombre_de_la_base_de_datos

# Jira Cloud
JIRA_API_TOKEN=tu_token_de_atlassian
JIRA_BASE_URL=https://tu-dominio.atlassian.net
JIRA_USER_EMAIL=tu_email_de_jira
```

El usuario de Jira debe tener permiso para consultar los tickets asignados. El usuario de Odoo debe poder leer `helpdesk.ticket`. El filtro de Odoo utiliza el Partner ID `6683` configurado actualmente para SMI.

## Ejecución

Ejecuta los procesos en este orden desde cualquier terminal:

```bash
python get_jira_smi_data.py
python odoo_extract_smi.py
python comparar_tickets.py
```

En macOS/Linux puede ser necesario usar `python3` en lugar de `python`. También se puede llamar al intérprete del entorno virtual sin activarlo.

### `get_jira_smi_data.py`

- Consulta Jira Cloud mediante `/rest/api/3/myself` y `/rest/api/3/search/jql`.
- Obtiene tickets asignados al usuario autenticado creados o actualizados en los últimos 20 días.
- Sigue la paginación de Jira y no queda limitado a los primeros 100 tickets.
- Genera `reportes_jira/tickets_smi_jira_YYYY-MM-DD.csv`.

### `odoo_extract_smi.py`

- Se conecta a Odoo mediante XML-RPC.
- Obtiene tickets de SMI creados o modificados en los últimos 20 días.
- Genera un reporte diario en `reportes csv - smi/` y actualiza `tickets_smi_consolidado.csv`.

### `comparar_tickets.py`

- Selecciona el CSV diario más reciente de Jira y Odoo; excluye el consolidado de Odoo.
- Compara `ID_unico` de Jira con `Number ID` de Odoo.
- Actualiza el CSV diario de Odoo con la URL de Jira cuando existe coincidencia.
- Genera `reportes_csv/comparacion_tickets_YYYY-MM-DD.csv`.

## Validación local

Para comprobar la sintaxis sin conectarse a las APIs:

```bash
python -m compileall -q odoo_extract_smi.py get_jira_smi_data.py comparar_tickets.py
```

La conexión real no puede validarse sin red y credenciales válidas. Los scripts informan si faltan variables del `.env`, si falla la autenticación o si la API no está disponible.

## Solución de problemas

- **`ModuleNotFoundError`**: activa `.venv` o ejecuta `python -m pip install -r requirements.txt` con el mismo intérprete que usarás para ejecutar los scripts.
- **Error de autenticación**: revisa nombres, valores y permisos de las variables del `.env`; en Jira usa un API token, no la contraseña.
- **Timeout o error de conexión**: comprueba Internet, VPN, proxy y URLs; Odoo puede requerir acceso a la red corporativa.
- **No se encontraron tickets**: confirma que el usuario está asignado a tickets recientes y que el Partner ID de Odoo es correcto.
- **CSV abierto en Excel**: cierra el archivo antes de volver a ejecutar el script para evitar bloqueos en Windows.

## Seguridad y datos generados

`.env` está excluido de Git. Los reportes CSV pueden contener información operativa y deben tratarse como datos internos. No publiques credenciales ni reportes sin autorización.
