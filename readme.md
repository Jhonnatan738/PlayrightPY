<h1 align="center"> Playwright & Python Automation Suite (Screenplay Pattern)</h1>

<p align="center">
  <img src="https://img.shields.io/badge/python-%233776AB.svg?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/playwright-%232EAD33.svg?style=for-the-badge&logo=playwright&logoColor=white" />
  <img src="https://img.shields.io/badge/pytest-%230A9EDC.svg?style=for-the-badge&logo=pytest&logoColor=white" />
  <img src="https://img.shields.io/badge/pytest--html-%23E34F26.svg?style=for-the-badge&logo=html5&logoColor=white" />
  <img src="https://img.shields.io/badge/github%20actions-%232671E5.svg?style=for-the-badge&logo=githubactions&logoColor=white" />
</p>

## Sobre el Proyecto

Este repositorio alberga un **framework de automatización avanzado e independiente**, diseñado bajo los más altos estándares de la ingeniería de software (*Clean Architecture*). En lugar del Page Object Model tradicional, este ecosistema ha sido estructurado pieza a pieza utilizando el patrón **Screenplay**, logrando pruebas modulares, altamente reutilizables y desacopladas de la interfaz técnica.

## Tech Stack

| Herramienta | Tecnología |
| :--- | :--- |
| **Lenguaje** | ![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white) v3.11+ |
| **Automatización** | ![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=flat-square&logo=playwright&logoColor=white) (Async/Sync API) |
| **Test Runner** | ![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white) Framework |
| **Entorno/Gestión** | ![Conda](https://img.shields.io/badge/Conda-44A833?style=flat-square&logo=anaconda&logoColor=white) / Pip |
| **Estrategia** | Patrón de Diseño Screenplay (Actors, Tasks, Questions) |
| **Reporting** | pytest-html (Reporte HTML autocontenido con pasos en lenguaje natural y capturas de cada paso) |
| **CI/CD** | GitHub Actions (ejecución local y en Docker con el reporte publicado como artefacto) |

---

## Arquitectura del Framework (Screenplay Pattern)

La arquitectura rompe con el acoplamiento clásico del POM, organizando la suite alrededor de los conceptos del diseño guiado por el comportamiento del usuario:

* **Actores (`Actors`):** Los protagonistas de las pruebas. Cada actor cuenta con **Habilidades** (`Abilities`), como `BrowseTheWeb`, encapsulando el contexto del navegador de Playwright.
* **Tareas (`Tasks`):** Flujos de alto nivel que representan acciones del negocio (ej. `BuscarEnGoogle`). Se redactan emulando el lenguaje natural de los pasos de BDD/Gherkin.
* **Interacciones e Interfaz (`UI`):** Separación absoluta de selectores web (Locators), asegurando que los cambios en el DOM solo impacten un único archivo de configuración.
* **Preguntas (`Questions`):** La capa encargada de las aserciones. El actor interroga el estado de la aplicación de manera semántica, eliminando validaciones directas en el script principal.

## Escenarios de Automatización

- ✅ **Motores de Búsqueda y Navegación:** Validación de flujos de interacción rápidos y control de estados en el DOM.
- ✅ **Captura Dinámica de Pasos:** Registro cronológico de acciones interpretadas por el actor directamente en la bitácora de ejecución.
- ✅ **Gestión Aislada de Entornos:** Configuración robusta para prevenir la colisión de contextos virtuales en Python.

## Reportería & Evidencias con pytest-html

> [!IMPORTANT]
> **Documentación Viva:** Gracias al patrón Screenplay combinado con el registro de pasos del framework, los reportes técnicos se transforman automáticamente en documentación legible para perfiles de negocio (Product Owners / QAs Manuales).

* **Pasos Detallados:** Cada tarea, interacción y verificación del actor se desglosa cronológicamente y de forma anidada, con su estado y duración.
* **Evidencia Visual Interactiva:** El framework adjunta capturas de pantalla (`.png`) automáticas en puntos clave del flujo del actor.
* **Un Solo Archivo:** El reporte se genera en `reports/reporte.html` con las imágenes incrustadas; se puede descargar, compartir y abrir en cualquier navegador sin servidor.
* **Diagnóstico de Fallos:** Cuando una prueba falla, el paso se marca en rojo y se adjunta una captura del momento del fallo junto con la traza del error.

---

## 🐳 Arquitectura y Ejecución en Docker

Para garantizar la portabilidad absoluta del framework y evitar el clásico *"en mi máquina sí funciona"*, el proyecto está estructurado para ejecutarse de manera aislada dentro de contenedores. Esto permite correr las pruebas en entornos headless de integración continua sin preocuparse por las dependencias del sistema operativo o las versiones locales de los navegadores.

El flujo de infraestructura parte de una imagen oficial de Python e instala Playwright junto con los navegadores y sus dependencias del sistema:

* **Aislamiento Total:** El contenedor empaqueta el entorno virtual, las variables de entorno, las dependencias de Python y los binarios de los navegadores (`chromium`, `firefox`, `webkit`).
* **Volúmenes Dinámicos:** Mapeo de la carpeta de resultados para extraer las evidencias (`reports/`) directamente a la máquina host tras finalizar la ejecución.

### Ejecución con Docker

Funciona igual en Windows, Linux y macOS. Solo requiere Docker (en Windows y macOS, Docker Desktop ya incluye Docker Compose).

```bash
docker compose run --rm pruebas
```

La primera vez construye la imagen automáticamente. Al terminar, el reporte queda en `reports/reporte.html`.

Si se modifica `requirements.txt`, reconstruir la imagen con:

```bash
docker compose build
```

---

## Ejecución Local

1. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **Ejecutar la suite:**
   ```bash
   pytest
   ```

   Opciones útiles de `pytest-playwright`: `--headed` para ver el navegador, `--browser firefox` o `--browser webkit` para cambiar de motor.

3. **Ver el reporte:** abrir `reports/reporte.html` en el navegador.

## Estructura del Proyecto

```
PlayrightPY/
├── actions/      Interacciones atómicas (ingresar texto, dar click, abrir página)
├── tasks/        Tareas de negocio (iniciar sesión, agregar productos, checkout)
├── questions/    Preguntas que el actor responde para las aserciones
├── ui/           Selectores de cada pantalla
├── utils/        Actor, habilidades, registro de pasos del reporte y diccionario de pasos
├── .github/      Pipeline de GitHub Actions
├── conftest.py   Integración del registro de pasos con pytest-html
├── main.py       Escenario: compra de dos productos en saucedemo.com
├── pytest.ini
├── compose.yaml
├── requirements.txt
└── Dockerfile
```

## Integración Continua (GitHub Actions)

El workflow [`.github/workflows/tests.yml`](.github/workflows/tests.yml) se ejecuta en cada `push` y `pull request` hacia `main` y `develop`, y también de forma manual desde la pestaña **Actions**:

* **Pruebas E2E (Python):** instala dependencias y Chromium en el runner y ejecuta la suite.
* **Pruebas E2E (Docker):** construye la imagen y ejecuta la suite dentro del contenedor.

El pipeline falla si alguna prueba falla. En ambos casos el reporte HTML se publica como artefacto (`reporte-pruebas` y `reporte-pruebas-docker`), descargable desde el resumen de la ejecución aunque las pruebas fallen.
