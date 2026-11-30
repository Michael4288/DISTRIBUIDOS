# DISTRIBUIDOS - Sistema de Cooperativa (`siscoop`)

Proyecto en Django con gestión de personas, socios, cajeras, ahorros, préstamos (tabla de amortización con cuota fija) y registro/estado de amortizaciones.

## Requisitos previos
* Python 3.11 o superior instalado.

## Cómo ejecutar el proyecto desde cero

1. **Clonar el repositorio y entrar a la carpeta:**
   ```bash
   git clone https://github.com/Michael4288/DISTRIBUIDOS.git
   cd DISTRIBUIDOS
   ```

2. **Crear y activar el entorno virtual:**
   * En Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   * En Linux / macOS:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Preparar la base de datos (si borras `db.sqlite3` para empezar desde cero):**
   ```bash
   python manage.py migrate
   ```

5. **Crear tu propio usuario administrador (para entrar a `/admin/`):**
   ```bash
   python manage.py createsuperuser
   ```
   *(O si prefieres cambiar la contraseña del usuario `admin` ya existente: `python manage.py changepassword admin`.)*

6. **Iniciar el servidor:**
   ```bash
   python manage.py runserver
   ```

## Qué datos debes registrar o cambiar para usarlo con tus propios datos
* **Personas:** entra a `http://127.0.0.1:8000/administracion/personas/nueva/` (o en `/admin/` → **Personas**) para agregar/editar nombres, CI y correo.
* **Socios:** entra a `http://127.0.0.1:8000/admin/admins/socio/add/`, elige una `Persona` y asígnale su número de socio (ej. `001`, `002`).
* **Cajeras:** entra a `http://127.0.0.1:8000/admin/admins/cajera/add/`, elige una `Persona` y asígnale su código `item`.

## Rutas principales
* **Lista de Préstamos Accedidos:** `http://127.0.0.1:8000/prestamos/`
* **Nuevo Préstamo (genera tabla de cuota fija):** `http://127.0.0.1:8000/prestamos/nuevo/`
* **Estado de Préstamos:** `http://127.0.0.1:8000/prestamos/estados/`
* **Lista de Amortizaciones:** `http://127.0.0.1:8000/prestamos/amortizaciones/`
* **Registrar Amortización:** `http://127.0.0.1:8000/prestamos/amortizaciones/nueva/`
* **Personas:** `http://127.0.0.1:8000/administracion/index`
* **Panel Admin:** `http://127.0.0.1:8000/admin/`
