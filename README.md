# Microservicio de Predicción Climática

[![Pipeline CI/CD](https://github.com/MartinLopez1011/microservicio-clima/actions/workflows/ci.yml/badge.svg)](https://github.com/MartinLopez1011/microservicio-clima/actions/workflows/ci.yml)
[![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=MartinLopez1011_microservicio-clima&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=MartinLopez1011_microservicio-clima)
[![Coverage](https://sonarcloud.io/api/project_badges/measure?project=MartinLopez1011_microservicio-clima&metric=coverage)](https://sonarcloud.io/summary/new_code?id=MartinLopez1011_microservicio-clima)

Microservicio REST desarrollado con Python y FastAPI. Expone un endpoint de consulta meteorológica, salud y métricas Prometheus, con CI/CD automatizado en GitHub Actions, observabilidad (Prometheus, Grafana, cAdvisor, CloudWatch Logs) y despliegue en AWS EC2.

**Tiempo de último despliegue en AWS EC2:** <!-- deploy-time -->10s<!-- /deploy-time -->

---

## Índice

1. [Requisitos e Instalación Local](#requisitos-e-instalación-local)
2. [Ejecución de Pruebas Automatizadas](#ejecución-de-pruebas-automatizadas)
3. [Especificación de Endpoints](#especificación-de-endpoints)
4. [Observabilidad y Despliegue en Nube (AWS EC2 / k3s)](#observabilidad-y-despliegue-en-nube-aws-ec2--k3s)
5. [Estrategias y Modelos de Ramificación (Branching Strategies)](#estrategias-y-modelos-de-ramificación-branching-strategies)
6. [Guía de Buenas Prácticas para el Uso de Repositorios DevOps](#guía-de-buenas-prácticas-para-el-uso-de-repositorios-devops)
7. [Contenerización con Docker](#contenerización-con-docker)
8. [Integración y Entrega Continua (CI/CD) en GitHub Actions](#integración-y-entrega-continua-cicd-en-github-actions)
9. [Trazabilidad del Flujo Colaborativo Simulado](#trazabilidad-del-flujo-colaborativo-simulado)

---

## Requisitos e Instalación Local

### Requisitos Previos

- Python 3.11 o superior.
- Gestor de paquetes `pip`.
- Git instalado y configurado en el sistema.

### Instalación de Dependencias

Se recomienda la creación de un entorno virtual:

```bash
# Crear entorno virtual
python -m venv .venv

# Activar entorno virtual
# En Windows (PowerShell):
.venv\Scripts\Activate.ps1
# En Linux / macOS:
source .venv/bin/activate

# Instalar dependencias de producción y desarrollo
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### Ejecución del Servidor

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

El servicio estará disponible en `http://127.0.0.1:8000` y la documentación interactiva Swagger UI en `http://127.0.0.1:8000/docs`.

---

## Ejecución de Pruebas Automatizadas

El proyecto incluye una suite de pruebas unitarias y de integración implementadas con `pytest` y `TestClient` (configurada en `pytest.ini`):

```bash
pytest
```

Estas pruebas verifican:
- Código de estado HTTP 200 en `/weather`, `/health` y `/metrics`, más `HTTP 500` en `/error-test` y casos negativos (`404`/`405`).
- Integridad y tipado de los campos devueltos en el esquema JSON (`location`, `temperature`, `status`, `wind_speed_kmh`).
- Comportamiento y cabeceras de seguridad del middleware CORS.
- Cobertura de líneas y ramas igual o superior al 80%.

---

## Especificación de Endpoints

- **`GET /weather`**: Retorna el pronóstico climático (`HTTP 200 OK`):
  ```json
  { "location": "Valparaíso", "temperature": 18, "status": "Soleado", "wind_speed_kmh": 12 }
  ```
- **`GET /health`**: Comprobación de salud y trazabilidad de versión (`{"status": "ok", "version": "<GIT_SHA>"}`) para Docker y sondas de Kubernetes.
- **`GET /metrics`**: Métricas en formato Prometheus (`prometheus-fastapi-instrumentator`).
- **`GET /error-test`**: Genera un `HTTP 500` controlado para validar métricas de errores y alertas en Prometheus/Grafana.
- **Trazabilidad y Logs JSON:** Todas las respuestas propagan `X-Request-ID` y emiten logs JSON estructurados a `stdout` (recolectados por Promtail/Loki o CloudWatch `awslogs`).

---

## Observabilidad y Despliegue en Nube (AWS EC2 / k3s)

### Flujo End-to-End (Commit a Monitoreo)

```text
Commit / PR ──► CI/CD (PyTest >=80% · Ruff · Hadolint/Actionlint · Snyk · SonarCloud · Integration)
                      │ (solo push a main — compuertas fail-closed)
                      ▼
               Deploy SSH a AWS EC2 (k3s / Docker Compose, APP_VERSION=${GITHUB_SHA})
                      ├──► Pushgateway ──► Métricas CI/CD (deploy_duration, test_coverage) en Grafana
                      └──► Runtime ──────► Prometheus (scrape 15s + alert_rules) + cAdvisor ──► Grafana
                                           Logs JSON (X-Request-ID) ──► Promtail/Loki & CloudWatch Logs
```

### Tabla de Decisiones Técnicas y Gobernanza

| Herramienta | ¿Qué pregunta responde? | ¿Qué bloquea / alerta? | Acción técnica que habilita |
| :--- | :--- | :--- | :--- |
| **Pytest (`pytest.ini`, `>=80%`) + Ruff** | ¿El código cumple lógica, estilo y cobertura de líneas/ramas sin regresiones? | Falla `test-app` y bloquea el pipeline si falla un test, hay error Ruff o cobertura `< 80%`. | Corregir lógica o añadir pruebas AAA antes de integrar. |
| **Snyk + pip-audit (SCA & Docker)** | ¿Existen CVEs `high`/`critical` en dependencias o en la imagen Docker? | Bloquea `snyk` (fail-closed si falta `SNYK_TOKEN` o hay vulnerabilidad). | Actualizar `requirements.txt` o parchar capas del contenedor. |
| **SonarCloud + Bandit (SAST)** | ¿Hay vulnerabilidades estáticas, bugs o deuda técnica en el repositorio? | Bloquea `sonar` (`sonar.qualitygate.wait=true`, fail-closed). | Remediar hallazgos SAST/calidad señalados en el PR. |
| **Branch Protection (`main`/`develop`)** | ¿Todo cambio pasó por PR y los 5 checks obligatorios en verde? | Bloquea pushes directos y merges con compuertas fallidas. | Garantiza gobernanza GitFlow y protege producción. |
| **Prometheus + Pushgateway + cAdvisor + Grafana** | ¿El servicio está `up`? ¿Cuál es su RPS, tasa 5xx, latencia, CPU/RAM, cobertura y tiempo de despliegue? | Dispara alertas (`ApiClimaDown`, `ApiClimaHighErrorRate`, `ApiClimaHighLatency`, `CiTestCoverageBelowThreshold`). | Diagnosticar cuellos de botella, ajustar `resources.limits`, escalar réplicas o ejecutar *rollback*. |
| **Loki + Promtail / CloudWatch Logs** | ¿Qué traza exacta (`X-Request-ID`, `version`, `status_code`) causó un error en producción? | Preserva y centraliza logs JSON fuera del contenedor efímero. | Correlacionar errores 5xx con la versión exacta desplegada para corregir la causa raíz. |

### Ejecución Local y Despliegue en AWS EC2

> [!NOTE]
> **Cuenta Comercial de AWS:** El despliegue en nube se realizó sobre una **cuenta comercial de AWS** (en lugar de AWS Academy). Por control de costos (FinOps), la instancia EC2 se enciende solo bajo demanda y se detiene al finalizar las pruebas.

- **Stack local (`observability/docker-compose.yml`):**
  ```bash
  cd observability && docker compose up -d --build
  ```
  Accesos: API `:8000` · Prometheus `:9090` (Alertas: `/alerts`) · Pushgateway `:9091` · Grafana `:3000` (`admin`/`admin`, dashboard de 9 paneles incluyendo CI/CD y logs Loki) · cAdvisor `:8080`.
- **Despliegue en AWS EC2 (`k3s` o Compose):**
  - El job `deploy` inyecta `APP_VERSION=${GITHUB_SHA}`, aplica `k8s/` (con `ConfigMap` de Prometheus/alertas, Grafana y Pushgateway en NodePorts `30080`, `30090`, `30091`, `30300`) si `k3s` está activo o levanta `observability/docker-compose.yml`, y publica `ci_deploy_duration_seconds` y `ci_test_coverage_percent` en Pushgateway.
- **Demo de bloqueo de seguridad (SCA):**
  ```bash
  git checkout -b test/demo-bloqueo-seguridad
  echo "pyyaml==5.3.1" >> requirements.txt
  git commit -am "test(security): prueba bloqueo SCA" && git push -u origin test/demo-bloqueo-seguridad
  ```
  Al abrir el PR hacia `main`, `snyk` falla por severidad `high`/`critical` y Branch Protection bloquea el merge.

---

## Estrategias y Modelos de Ramificación (Branching Strategies)

### Análisis de Modelos: GitFlow, GitHub Flow y Trunk-Based

En el desarrollo de software moderno y la adopción de prácticas DevOps, la estrategia de ramificación define las reglas para aislar, integrar y desplegar código de forma colaborativa, minimizando conflictos y maximizando la estabilidad del software.

#### 1. GitFlow
Propuesto por Vincent Driessen, es un modelo robusto y estructurado basado en ramas de larga duración (`main` y `develop`) y ramas transitorias especializadas (`feature/*`, `release/*`, `hotfix/*`).
- **`main`**: Almacena el historial oficial de lanzamientos en producción. Cada commit en esta rama corresponde a una versión estable y etiquetada (tag).
- **`develop`**: Rama de integración continua donde convergen las funcionalidades terminadas antes de preparar un release.
- **`feature/*`**: Ramas aisladas creadas desde `develop` para desarrollar nuevas capacidades, integradas mediante Pull Requests tras revisión.
- **`hotfix/*`**: Ramas de emergencia originadas directamente desde `main` para resolver fallos críticos en producción sin interrumpir el trabajo en curso en `develop`.

#### 2. GitHub Flow
Es un flujo de trabajo simplificado, centrado en entrega continua y ciclos rápidos de despliegue:
- Posee una única rama principal (`main` o `master`), la cual **siempre** debe estar en un estado desplegable a producción.
- Para cualquier cambio, se crea una rama descriptiva directamente desde `main`.
- La integración se realiza mediante Pull Request, donde se ejecutan pruebas automáticas y revisión por pares.
- Una vez aprobado el PR, el código se despliega a producción antes o inmediatamente después de hacer el merge en `main`.

#### 3. Trunk-Based Development (TBD)
Es la estrategia predilecta en organizaciones con alta madurez DevOps (ej. Google, Meta):
- Todos los desarrolladores realizan commits frecuentemente en una única rama troncal (`trunk` o `main`), ya sea directamente o a través de ramas efímeras de muy corta vida (menos de 24 a 48 horas).
- Depende de una infraestructura de CI extraordinariamente rápida y confiable que valide cada cambio en minutos.
- Utiliza **Feature Flags** (Feature Toggles) para desacoplar el despliegue del código del lanzamiento de la funcionalidad a los usuarios finales.

---

### Tabla Comparativa de Modelos

| Criterio | GitFlow | GitHub Flow | Trunk-Based Development |
| :--- | :--- | :--- | :--- |
| **Complejidad de Ramas** | Alta (múltiples ramas de larga duración y soporte) | Baja (una rama principal + ramas breves) | Mínima (una única rama troncal `main`/`trunk`) |
| **Ramas Principales** | `main` (producción) y `develop` (integración) | Solo `main` | Solo `main` / `trunk` |
| **Frecuencia de Despliegue** | Programada / por versiones (Releases periódicos) | Continua (múltiples despliegues diarios a producción) | Altísima frecuencia (integraciones múltiples al día) |
| **Manejo de Errores Críticos** | Ramas dedicadas `hotfix/*` desde `main` | Rama temporal desde `main` con despliegue inmediato | Fix directo en el troncal o desactivación con Feature Flag |
| **Madurez de CI/CD Requerida** | Media (automatización de compilación y pruebas por rama) | Alta (pruebas y despliegue continuo automáticos) | Muy Alta (tests e2e ultrarrápidos, telemetría y flags) |
| **Mantenimiento de Versiones** | Excelente (facilita mantener versiones legacy concurrentes) | Bajo (solo la última versión en producción existe) | Bajo (el troncal siempre avanza hacia adelante) |
| **Riesgo de "Merge Hell"** | Moderado a Alto si las ramas de soporte duran demasiado | Bajo | Casi nulo (integraciones pequeñas y frecuentes) |

---

### Justificación Técnica del Modelo Seleccionado

Para este microservicio se ha implementado y justificado la adopción de **GitFlow**, fundamentada en los siguientes factores técnicos y organizacionales:

1. **Aislamiento Seguro entre Desarrollo y Producción:**  
   Al tratarse de una arquitectura orientada a microservicios que alimenta servicios dependientes, la separación estricta entre la rama de integración (`develop`) y la rama de producción (`main`) garantiza que ningún cambio experimental o en desarrollo impacte la disponibilidad del entorno productivo.
2. **Control y Auditoría de Cambios mediante Quality Gates:**  
   GitFlow exige que cada nueva característica sea aislada en una rama `feature/*` y evaluada mediante Pull Requests antes de incorporarse a `develop`. Esto facilita la revisión de pares, la trazabilidad del código y la ejecución del pipeline CI previo al merge.
3. **Flujo Estandarizado de Respuesta ante Incidentes (`hotfix/*`):**  
   Permite corregir incidencias críticas en producción de forma inmediata mediante ramas `hotfix/*` derivadas de `main`, aplicando el parche directamente a producción y luego retroalimentando la rama `develop`, sin verse obligado a publicar características incompletas que aún residan en el flujo de desarrollo.
4. **Por qué no GitHub Flow:**  
   GitHub Flow asume un entorno de despliegue continuo a producción tras cada merge en `main`. Omitir una rama de integración (`develop`) incrementaría el riesgo de inestabilidad en la rama principal durante ciclos de validación grupal.
5. **Por qué no Trunk-Based Development:**  
   Trunk-Based requiere una arquitectura de Feature Flags madura y un suite exhaustivo de pruebas end-to-end con monitoreo sintético avanzado. Para la fase actual del microservicio, GitFlow proporciona las salvaguardas estructurales necesarias para evitar regresiones.

---

## Guía de Buenas Prácticas para el Uso de Repositorios DevOps

Esta guía establece el estándar operativo para equipos de desarrollo en entornos DevOps ágiles y colaborativos, cubriendo los 4 pilares fundamentales exigidos para la gestión de repositorios:

### 1. Naming de Ramas y Flujos de Merge

La nomenclatura de ramas debe ser semántica, autodescriptiva y en minúsculas, utilizando guiones para separar palabras (`kebab-case`).

- **Funcionalidades (`feature/<nombre>`):**  
  Nuevas capacidades del microservicio. Nacen desde `develop` y se integran exclusivamente a `develop`.  
  *Ejemplo:* `feature/weather-endpoint`, `feature/contenedores-orquestacion`.
- **Correcciones críticas (`hotfix/<nombre>`):**  
  Reparación de bugs críticos detectados en producción. Nacen desde `main`, se integran a `main` y posteriormente se sincronizan hacia `develop`.  
  *Ejemplo:* `hotfix/cors-error`.
- **Preparación de lanzamientos (`release/<versión>`):**  
  Estabilización de una versión próxima a publicarse. Nacen desde `develop` y se integran tanto a `main` como a `develop`.  
  *Ejemplo:* `release/v2.0.0`.

#### Políticas de Protección de Ramas
- **Prohibición de push directo:** Tanto `main` como `develop` están protegidas; todos los cambios deben ingresar a través de Pull Requests.
- **Revisión obligatoria:** Al menos un desarrollador del equipo debe aprobar el Pull Request antes de su fusión.
- **Comprobaciones de estado obligatorias (Status Checks):** El pipeline CI/CD (`ci.yml`) debe finalizar exitosamente antes de habilitar el botón de merge.
- **Eliminación post-merge:** Toda rama de soporte (`feature/*`, `hotfix/*`) debe eliminarse del repositorio remoto una vez que su PR haya sido integrado para evitar ramas huérfanas.

---

### 2. Convenciones de Mensajes de Commit

El equipo adopta el estándar internacional **Conventional Commits (v1.0.0)** para garantizar un historial limpio, legible y automatizable.

#### Formato Estándar
```text
<tipo>(<alcance opcional>): <descripción concisa en modo imperativo y minúsculas>

[cuerpo explicativo opcional del cambio y su motivación]

[referencias a issues, pull requests o breaking changes opcionales]
```

#### Tipos Permitidos
- `feat:` Incorporación de una nueva funcionalidad.
- `fix:` Corrección de un defecto o error de software.
- `docs:` Modificaciones exclusivas en la documentación (README, especificaciones).
- `test:` Inclusión o corrección de pruebas unitarias o de integración.
- `ci:` Cambios en pipelines de automatización o workflows (GitHub Actions).
- `refactor:` Reestructuración de código que no añade funcionalidades ni corrige bugs.
- `chore:` Tareas rutinarias de mantenimiento, dependencias o tooling.

#### Ejemplos Aplicados
```text
feat(docker): contenerizacion multi-stage y orquestacion con redis y politicas de escalabilidad
ci(actions): pipeline con pruebas pytest, cobertura 80, escaneos de seguridad y despliegue simulado
fix(docker): corrige CMD con uvicorn, usuario no-root, healthcheck /weather y limites de recursos
fix(ci): corrige sintaxis de job deploy-simulated y bloqueos SAST/SCA en pipeline
```

---

### 3. Estructura del Proyecto y Organización de Carpetas

La arquitectura del repositorio sigue una separación limpia de responsabilidades (Clean Directory Layout), separando código de aplicación, pruebas, pipelines, contenerización y metadatos de configuración:

```text
microservicio-clima/
├── .github/
│   ├── dependabot.yml           # Escaneo semanal automatizado de dependencias
│   └── workflows/
│       └── ci.yml               # Pipeline CI/CD de 6 jobs con compuertas fail-closed y despliegue EC2
├── k8s/                         # Manifiestos Kubernetes (api-clima, prometheus+alertas, grafana, pushgateway)
├── observability/               # Stack Docker Compose (Prometheus, Pushgateway, Loki, Promtail, Grafana, cAdvisor)
├── .dockerignore                # Exclusiones del contexto Docker
├── .gitignore                   # Exclusión de binarios, cachés y entornos virtuales
├── docker-compose.yml           # Orquestación base (API + Redis)
├── Dockerfile                   # Multi-stage segura no-root con Python 3.12-slim y APP_VERSION
├── main.py                      # FastAPI (/weather, /health, /metrics, /error-test), logs JSON y X-Request-ID
├── test_main.py                 # Suite AAA (unit, contract, functional) con 100% cobertura
├── pytest.ini                   # Políticas declarativas de pruebas y cobertura líneas/ramas >= 80%
├── requirements.txt             # Dependencias de producción
├── requirements-dev.txt         # Dependencias de desarrollo y calidad (pytest, pytest-cov, ruff, bandit)
└── README.md                    # Documentación técnica integral
```

---

### 4. Control de Versiones: SemVer, Git Tags y GitHub Releases

El control de versiones garantiza trazabilidad histórica, reproducibilidad de despliegues y comunicación clara de cambios a clientes y operadores del sistema.

#### Estándar Semantic Versioning (SemVer 2.0.0)
El versionado del proyecto sigue la convención `vMAJOR.MINOR.PATCH`:

- **MAJOR (v1.0.0 / v2.0.0):** Cambios arquitectónicos mayores o modificaciones que rompen compatibilidad con versiones anteriores.
- **MINOR (v1.1.0):** Incorporación de nuevas funcionalidades que mantienen compatibilidad hacia atrás.
- **PATCH (v1.0.1):** Corrección de errores y vulnerabilidades que conservan compatibilidad total.

#### Estrategia de Etiquetado con Git Tags
```bash
# Crear un tag anotado sobre el commit actual en la rama main
git tag -a v2.0.0 -m "Release v2.0.0: Pipeline CI/CD completo, seguridad SAST/SCA y orquestacion con Docker Compose"

# Publicar el tag específico en el repositorio remoto GitHub
git push origin v2.0.0
```

---

## Contenerización con Docker

El microservicio se encuentra completamente contenerizado mediante una arquitectura **Multi-stage Build** definida en el [`Dockerfile`](Dockerfile), siguiendo las mejores prácticas de la industria en seguridad, rendimiento y reproducibilidad:

### Características de la Contenerización:
1. **Construcción Multi-etapa (`python:3.12-slim`):** La etapa `builder` compila e instala las dependencias en `/install`, mientras que la etapa final de producción copia únicamente los paquetes requeridos y el código fuente (`main.py`), reduciendo el tamaño de la imagen y la superficie de ataque.
2. **Usuario sin Privilegios (`appuser`):** La aplicación se ejecuta bajo un usuario y grupo del sistema sin privilegios (`appuser:appgroup`), garantizando el principio de mínimo privilegio (Least Privilege) y evitando posibles escaladas de privilegios en el host.
3. **Caché de Capas (Layer Caching):** Se copia e instala `requirements.txt` previo al código de negocio, acelerando los tiempos de compilación cuando no cambian las dependencias.
4. **Healthcheck Nativo:** Se incluye una comprobación de salud periódica que evalúa la disponibilidad del endpoint `http://localhost:8000/weather`.

### Comandos de Construcción y Ejecución Local con Docker:

```bash
# Construir la imagen Docker localmente
docker build -t microservicio-clima:1.0 .

# Ejecutar el contenedor mapeando el puerto 8000
docker run -d --name clima-service -p 8000:8000 microservicio-clima:1.0

# Comprobar estado y healthcheck del contenedor
docker ps

# Probar el microservicio en ejecución
curl http://localhost:8000/weather

# Ver logs del contenedor
docker logs clima-service

# Detener y eliminar el contenedor
docker stop clima-service && docker rm clima-service
```

---

## Integración y Entrega Continua (CI/CD) en GitHub Actions

El repositorio cuenta con una arquitectura CI/CD endurecida de **6 etapas (Jobs)** orquestada mediante [`.github/workflows/ci.yml`](.github/workflows/ci.yml), con compuertas bloqueantes *fail-closed*.

### Arquitectura y Diagrama de Flujo del Pipeline

```mermaid
flowchart TD
    subgraph Triggers ["Disparadores Git"]
        T1["Push a develop / main"]
        T2["Pull Request a develop / main"]
    end

    subgraph Stage1 ["Fase 1: Calidad y Validación Estática (Paralela)"]
        T1 --> J1["Job 1: test-app (Ruff + PyTest + Cobertura >= 80%)"]
        T2 --> J1
        T1 --> J2["Job 2: validate-static (Hadolint + Actionlint)"]
        T2 --> J2
        J1 --> ART[("Artefactos: coverage.xml + junit-report.xml")]
    end

    subgraph Stage2 ["Fase 2: Seguridad DevSecOps Fail-Closed (Paralela)"]
        J1 --> J3["Job 3: snyk (pip-audit + Snyk SCA + Docker Build SHA + Snyk Container)"]
        J2 --> J3
        J1 --> J4["Job 4: sonar (Bandit SAST + SonarCloud Quality Gate wait)"]
        J2 --> J4
    end

    subgraph Stage3 ["Fase 3: Pruebas Funcionales en Contenedor"]
        J3 --> J5["Job 5: test-integration (/health, X-Request-ID, /metrics, 500, 404, logs JSON)"]
        J4 --> J5
    end

    subgraph Stage4 ["Fase 4: Despliegue en Nube y Métricas CI/CD (solo push a main)"]
        J5 --> J6["Job 6: deploy (SSH AWS EC2: k3s/Compose + Pushgateway Grafana + deploy-time)"]
    end
```

---

### Detalle de los Jobs Automatizados

1. **`test-app`:** Ejecuta `ruff check` y `pytest` según `pytest.ini` (cobertura de líneas y ramas `>= 80%` bloqueante), publica `coverage.xml`/`junit-report.xml` y exporta el porcentaje de cobertura como output para Pushgateway/Grafana.
2. **`validate-static`:** Valida `Dockerfile` con **Hadolint** y `.github/workflows/ci.yml` con **Actionlint** (incluyendo `shellcheck`).
3. **`snyk`:** Compuerta SCA *fail-closed* (`pip-audit`, `snyk/actions/python` con `--severity-threshold=high`, build multi-stage etiquetado con `APP_VERSION=${GITHUB_SHA}` y `snyk/actions/docker`).
4. **`sonar`:** Compuerta SAST *fail-closed* (`bandit -r main.py -ll` y **SonarCloud** escaneando el repositorio con `-Dsonar.qualitygate.wait=true`).
5. **`test-integration`:** Levanta el contenedor Docker real y verifica por HTTP `/health` (con `version == GITHUB_SHA`), propagación de `X-Request-ID`, `/weather`, `/metrics`, `/error-test` (`500`), rutas inexistentes (`404`) y emisión de logs JSON estructurados.
6. **`deploy` (solo `push` a `main`):** Despliega por SSH en AWS EC2 (`k8s/` en `k3s` o `observability/docker-compose.yml`), mide la duración real, envía `ci_deploy_duration_seconds` y `ci_test_coverage_percent` a **Prometheus Pushgateway** para su visualización en Grafana y registra el tiempo de entrega.

---

### Garantía de Trazabilidad y Políticas de Calidad

1. **Trazabilidad End-to-End:** Cada despliegue inyecta `APP_VERSION=${GITHUB_SHA}` en el contenedor (visible en `/health` y en cada línea de log JSON junto a `X-Request-ID`), vinculando cualquier error en producción con el commit y Pull Request exacto que lo originó.
2. **Compuertas de Calidad y Seguridad (*Fail-Closed*):** Ningún cambio avanza a producción si falla `Ruff`, `PyTest (<80%)`, `Hadolint`, `Actionlint`, `Bandit`, `pip-audit`, `Snyk`, `SonarCloud Quality Gate` o `test-integration`, reforzado con Branch Protection Rules sobre `main` y `develop`.

---

### Seguridad Continua: Dependabot, Snyk y SonarCloud

El proyecto implementa el principio de **DevSecOps** integrando seguridad automatizada en cada nivel:

1. **GitHub Dependabot (`.github/dependabot.yml`):**
   - Rastreo semanal de dependencias de Python (`pip`), imágenes base (`docker`) y acciones de GitHub (`github-actions`).
   - Generación automática de Pull Requests con parches de seguridad al detectar vulnerabilidades.
2. **Análisis SAST y SCA (Bandit, pip-audit, Snyk y SonarCloud):**
   - **SCA (Software Composition Analysis):** Detecta vulnerabilidades conocidas en librerías de terceros e imágenes de contenedor.
   - **SAST (Static Application Security Testing):** Analiza el código fuente en reposo para identificar debilidades de seguridad y problemas de mantenibilidad antes del despliegue.

---

### Estrategia de Orquestación y Escalabilidad con Docker Compose

El archivo [`docker-compose.yml`](docker-compose.yml) define una arquitectura orquestada lista para entornos de mediana y gran envergadura:

- **Servicios Acoplados con Control de Salud (`depends_on: service_healthy`):** El servicio `api-clima` espera a que `redis-cache` (`redis:7-alpine`) responda `PONG` en su healthcheck antes de iniciar.
- **Segmentación de Redes (`frontend` y `backend`):** `api-clima` se conecta a ambas redes, mientras que `redis-cache` permanece aislado exclusivamente en la red `backend`, sin exposición de puertos al exterior.
- **Parámetros de Escalabilidad y Límites de Recursos:** Ambos contenedores definen cuotas estrictas de CPU (`cpus: "0.50"`) y memoria (`memory: 256M`) junto con reservas garantizadas (`reservations`) y descriptores de archivo (`ulimits.nofile: 65536`) para soportar alta concurrencia sin agotar los recursos del host.
- **Hardening de Seguridad en Runtime:** Se aplica `security_opt: [no-new-privileges:true]` en todos los servicios orquestados.

#### Comandos de Orquestación en Entorno Simulado:

```bash
# Levantar el stack orquestado (API + Redis) en segundo plano
docker compose up -d --build

# Comprobar el estado de los contenedores y sus healthchecks
docker compose ps

# Ejecutar prueba de humo sobre el servicio desplegado
curl http://localhost:8000/weather

# Detener el entorno simulado y remover volúmenes
docker compose down -v
```

---

## Trazabilidad del Flujo Colaborativo Simulado

El proyecto evidencia el cumplimiento del flujo GitFlow y la trazabilidad del código a través de los siguientes Pull Requests y ramas integradas en GitHub:

1. **`feature/setup-api` (PR #1):** Configuración inicial del framework FastAPI y estructura base del pipeline de GitHub Actions.
2. **`feature/weather-endpoint` (PR #2):** Implementación del endpoint de negocio `GET /weather` con entrega de métricas climáticas.
3. **`hotfix/cors-error` (PR #3):** Integración de urgencia directa para resolver el bloqueo por políticas de CORS en clientes web externos mediante `CORSMiddleware`.
4. **`feature/actualizar-documentacion` (PR #4):** Refactorización y ampliación de las especificaciones técnicas y operativas del microservicio.
5. **Release `v1.0.0`:** Etiquetado formal inmutable sobre la rama `main` y publicación del primer release del proyecto.
6. **`feature/contenedores-orquestacion` (PR #5):** Implementación de `Dockerfile` multi-stage y orquestación multicontenedor con Redis en `docker-compose.yml`.
7. **`feature/pipeline-cicd-seguridad` (PR #6 y PR #7):** Automatización del pipeline CI/CD de 5 etapas con cobertura obligatoria, bloqueos de seguridad SAST/SCA, ajuste de escaneo Snyk Container, despliegue simulado y documentación de trazabilidad.

---

### Comandos Git Clave Utilizados en el Ciclo de Vida

```bash
# Clonar el repositorio
git clone https://github.com/MartinLopez1011/microservicio-clima.git

# Creación e intercambio de rama de trabajo
git checkout -b feature/nueva-caracteristica

# Registro de cambios aplicando Conventional Commits
git add .
git commit -m "feat(weather): agrega soporte para pronóstico extendido"

# Publicación de la rama hacia el repositorio remoto
git push -u origin feature/nueva-caracteristica

# Sincronización y actualización de ramas
git checkout develop
git pull origin develop

# Creación de etiqueta de versión inmutable
git tag -a v2.0.0 -m "Release v2.0.0"
git push origin v2.0.0
```
