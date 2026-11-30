# dt-custom-service-proposal-jromero

Skill para Claude Code que estima esfuerzo, horas y entregables de servicios Dynatrace y genera la propuesta
como un correo `.eml` listo para revisar en Outlook. Las horas salen de una línea base de actividades en JSON,
versionada y trazable, no de la memoria del modelo.

Presentación del journey (v2): [docs/journey-estimacion-de-servicios-v2.pdf](docs/journey-estimacion-de-servicios-v2.pdf)

| | |
|---|---|
| Versión de la skill | 2.0.0 (`SKILL.md`) |
| Versión de la línea base | 1.1, actualizada el 2026-11-04 (`references/activity-baseline.json`) |
| Idioma | Español |
| Dependencias | Python 3, solo librería estándar |

## Contenido

- [Qué hace](#qué-hace)
- [Cómo funciona: el journey](#cómo-funciona-el-journey)
- [Requisitos e instalación](#requisitos-e-instalación)
- [Uso](#uso)
- [Flujo de la skill](#flujo-de-la-skill)
- [Línea base de actividades](#línea-base-de-actividades)
- [Reglas de estimación](#reglas-de-estimación)
- [Estructura del correo](#estructura-del-correo)
- [Scripts](#scripts)
- [Ajustes y recalibración](#ajustes-y-recalibración)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Consideraciones](#consideraciones)
- [Presentación del journey](#presentación-del-journey)

## Qué hace

1. Toma el contexto de la entrevista con el cliente: iniciativa, aplicaciones y componentes con cantidades,
   versiones, stages, tenant, cuentas cloud, IdP, integraciones, entregables y restricciones.
2. Revisa si están los datos que cambian horas. Si falta alguno, responde **solo** con las preguntas mínimas
   (máximo 8) y no estima. Genera con supuestos únicamente si el consultor lo pide de forma explícita.
3. Revisa el tenant del cliente en solo lectura con `dtctl`, cuando hay un contexto configurado, y coteja
   versiones, fin de soporte y prerrequisitos en la documentación oficial de Dynatrace.
4. Calcula las horas por fase con `scripts/estimate.py` a partir de `references/activity-baseline.json`.
5. Redacta la propuesta en JSON y genera el `.eml` con `scripts/build_proposal_eml.py`, que valida totales,
   límites de palabras, la regla de handover y los enlaces.
6. Responde con la tabla `Fase | h`, el total, la ruta del `.eml` y los hallazgos que cambiaron el riesgo.

Lo que **no** hace:

- No envía el correo. El `.eml` queda como borrador (`X-Unsent: 1`) para que el consultor lo revise.
- No suma el esfuerzo del cliente; lo describe en una nota bajo la tabla de fases.
- No estima extensiones custom: van con 0 h, se derivan a partner y se registran como riesgo.
- No reemplaza la decisión del consultor sobre las horas finales.

## Cómo funciona: el journey

![Journey de la entrevista a la versión inicial](docs/images/journey.drawio.png)

| Etapa | Quién | Resultado |
|---|---|---|
| 1. Entrevista | Cliente / consultor | Contexto del cliente en notas |
| 2. Contexto | Consultor / Claude | Contexto estructurado: cantidades, versiones y restricciones |
| 3. Validar datos | Claude / skill | Preguntas mínimas o luz verde |
| 4. Tenant y documentación | Claude / dtctl / docs | Riesgos y prerrequisitos con fuente oficial |
| 5. Estimar | Claude / línea base | Horas por fase trazables |
| 6. Versión inicial | Claude / consultor | Propuesta `.eml` lista para Outlook |

Si faltan datos, el flujo vuelve a la entrevista con las preguntas mínimas. Los ajustes del consultor
sobre la versión inicial alimentan la recalibración de la línea base.

![Stack: VS Code, Claude Code, skill y dtctl](docs/images/stack.drawio.png)

- **VS Code + Claude Code:** workspace y agente.
- **AGENTS.md / CLAUDE.md:** contexto `dtctl` por cliente y skills a priorizar.
- **Memoria de Claude Code:** preferencias y forma de trabajo del consultor.
- **Esta skill:** reglas (`SKILL.md`), línea base con horas y calibración (`activity-baseline.json`) y scripts.
- **Skills Dynatrace for AI (`dt-*`):** conocimiento de DQL y de cada dominio para revisar el tenant.
- **dtctl:** acceso de solo lectura al tenant del cliente.

## Requisitos e instalación

Requisitos:

- [Claude Code](https://code.claude.com/docs/en/overview) (CLI, extensión de VS Code o app de escritorio).
- Python 3 en el PATH. Los scripts usan solo la librería estándar (probados con Python 3.14).
- Opcional: [dtctl](https://github.com/Dynatrace/dtctl) con un contexto por cliente (por ejemplo `<cliente>_prod`)
  y las skills Dynatrace for AI.
- Outlook u otro cliente de correo que abra archivos `.eml`.

Instalación como skill personal:

```bash
# macOS / Linux / Git Bash
git clone https://github.com/JoseRomeroDT/dt-custom-service-proposal-jromero.git \
  ~/.claude/skills/dt-custom-service-proposal-jromero
```

```powershell
# Windows PowerShell
git clone https://github.com/JoseRomeroDT/dt-custom-service-proposal-jromero.git `
  "$env:USERPROFILE\.claude\skills\dt-custom-service-proposal-jromero"
```

Para usarla solo en un proyecto, clónala en `<proyecto>/.claude/skills/dt-custom-service-proposal-jromero`.
Claude Code lee `SKILL.md`; `README.md` y `docs/` no afectan su funcionamiento.

Verificación rápida (debe imprimir `Reproduce gloria-2026-10 -> OK`):

```bash
cd ~/.claude/skills/dt-custom-service-proposal-jromero
python -I scripts/estimate.py --ref
```

## Uso

Invócala con `/dt-custom-service-proposal-jromero` o con un pedido en lenguaje natural. Claude la carga cuando
detecta frases como "estimación de servicios", "propuesta de servicios", "estimación de esfuerzo, horas y
entregables", "cotizar horas" o "qué preguntas hacer para estimar".

Ejemplos de pedidos:

| Pedido | Qué hace la skill |
|---|---|
| "Estima los servicios para `<cliente>` con este contexto: ..." | Valida, estima y genera el `.eml`, o devuelve las preguntas si faltan datos |
| "¿Qué preguntas hago para estimar?" | Devuelve solo el listado mínimo de preguntas |
| "Genera con supuestos lo que falte" | Estima y registra cada dato faltante como supuesto en la sección 8 |
| "Baja la fase 3 a 40 h y regenera" | Ajusta esa fase, recalcula el handover y el total y regenera el `.eml` |
| "Cierra la propuesta" | Agrega el proyecto a `proyectos_referencia` y, si el ajuste fue sistemático, recalibra |

El archivo de salida se llama `propuesta-servicios-dynatrace-<slug>.eml` y queda en el directorio de trabajo.

## Flujo de la skill

| Paso | Qué hace | Notas |
|---|---|---|
| 1. Extraer | Toma del contexto cliente, objetivo, aplicaciones, componentes, versiones, stages, tenant, cloud, IdP, integraciones, entregables y restricciones | - |
| 2. Validar | Cruza el contexto con los `datos_requeridos` de cada actividad. Si existe un contexto `dtctl` del cliente, revisa el tenant en solo lectura con consultas acotadas | Las consultas consumen DPS del cliente: ventanas cortas |
| 3. Decidir | Datos completos: continúa. Faltan datos que cambian horas: responde solo con preguntas. Pedido explícito de supuestos: continúa y los registra | Sin estimación ni `.eml` mientras falten datos |
| 4. Cotejar | Verifica versiones, prerrequisitos y límites en docs.dynatrace.com, Dynatrace Hub y repositorios oficiales | Lo que no se valida pasa a prerrequisito o riesgo |
| 5. Estimar | Escribe el archivo de selección y ejecuta `estimate.py` | Actividad sin base: PERT y alta en el catálogo como `inicial` |
| 6. Redactar | Escribe la propuesta en JSON con la forma de `assets/example-proposal.json` | - |
| 7. Generar | Ejecuta `build_proposal_eml.py ... --check-links` | Corrige y regenera hasta que no haya errores |
| 8. Responder | Tabla `Fase \| h`, total, ruta del `.eml` y hallazgos | Avisa si valores `inicial` pesan en el total |

![Cómo decide la skill antes de estimar](docs/images/validacion.drawio.png)

## Línea base de actividades

`references/activity-baseline.json` es la única fuente de horas. Su estructura es
`fases[] > tipos_actividad[] > actividades[]`. Cada actividad tiene `horas_base` por `unidad`, `cantidad_ref`,
`dominio`, `consideraciones`, `calibracion` y `datos_requeridos`.

![Ejemplo: fase de dashboards](docs/images/linea-base.drawio.png)

### Fases

| Fase | Nombre | Actividades | Obligatoria | Entregable de la fase |
|---|---|---|---|---|
| F1 | Entendimiento, contextualización y diseño de arquitectura | 9 | Sí (salvo proyecto en curso) | Lineamientos técnicos y arquitectura (PDF) |
| F2 | Configuración inicial del tenant | 11 | No | Tenant con configuración inicial |
| F3 | Acompañamiento en la implementación de aplicaciones | 25 | No | Procedimiento de implementación por tipo de aplicación (PDF) |
| F4 | Templates y estrategia de automatización | 5 | No | Artefactos de automatización |
| F5 | SLO | 4 | No | SLO base como plantilla y SLO aplicados |
| F6 | Dashboards | 5 | No | Dashboards |
| F7 | RCA | 4 | No | Notebooks de análisis de problemas y guía de análisis asistido |
| F8 | Workflows | 6 | No | Workflows y alertas |
| F9 | Documentación y handover | 3 | Sí (salvo proyecto en curso) | Sesiones de transferencia, índice de entregables y acta de cierre |
| PC | Aplicación de cambios (proyecto en curso) | 1 | Solo en proyecto en curso | Cada tarea incluye verificación y traspaso |

### Estado de calibración

| Estado | Significado | Actividades |
|---|---|---|
| `calibrado` | Validado por el consultor en una propuesta real | 44 |
| `metodo-previo` | Ratio del método anterior, vigente hasta recalibrar | 7 |
| `inicial` | Valor de partida sin validar; la skill avisa cuando pesa en el total | 22 |
| **Total** | | **73** |

### Labels

- `tipo_actividad`: taller, diseño, configuración, acompañamiento, construcción, automatización, documentación,
  validación, transferencia y coordinación.
- `dominio`: 28 dominios (plataforma, acceso-iam, datos-openpipeline, infra-hosts, cloud-aws, kubernetes, slo,
  dashboards, workflows, iac, ia-asistida, migración, entre otros).
- `consideracion`: `replicable-por-stage`, `depende-de-terceros`, `requiere-datos-validados`, `legacy-sensible`,
  `bolsa-acompanamiento`, `incluye-revision`, `por-cantidad` y `fuera-de-alcance`.

### Stages y factores de ajuste

| Ajuste | Condición | Efecto | Fases |
|---|---|---|---|
| Stage adicional | Más de un stage (dev/qa/prd) | +25 % por stage con automatización, +50 % sin ella, en actividades `replicable-por-stage` | Por actividad |
| Tenant adicional | Un tenant por stage | +60 % por tenant adicional | F2 |
| `FA.legacy` | SO, runtime o base de datos cerca o fuera de soporte | ×1,25 | F3 |
| `FA.terceros` | IdP, red, SAP Basis, DBA o proveedor en la ruta crítica | ×1,2 | F2, F3, F8 |
| `FA.datos` | Datos que aún no llegan o no están validados | ×1,5 | F5, F6 |
| `FA.multiempresa` | Segmentación por empresa, aplicación y stage | +2 h | F1 |
| `FA.ventanas` | Cambios sujetos a ventanas formales por stage | ×1,15 | F3 |
| `FA.cero` | Dashboards o SLO desde cero, sin plantillas ni datos validados | ×2 | F5, F6 |

Los factores solo se aplican si el contexto los justifica. Todos están en calibración `inicial`, salvo
`FA.cero` (`metodo-previo`).

### Preguntas mínimas

El catálogo `preguntas_minimas` tiene 13 preguntas con prioridad y las actividades que afectan
(aplicaciones, componentes, stages, entregables, tenant, versiones, cloud, IdP, organización, notificación,
IaC, KPIs de negocio y uso de IA). Formato de respuesta:

```text
Para estimar necesito confirmar:
1. ¿Cuántas aplicaciones se implementan en este servicio y de qué tipo?
2. Por aplicación, ¿qué componentes y cuántos (hosts, funciones, clústeres, bases de datos, SAP)?
3. ¿Qué stages entran en el alcance (dev, qa, prd)?
4. ¿Cuántos dashboards, SLO, notebooks y workflows esperan?
```

No se pregunta lo que el contexto ya responde, lo que se verifica en la documentación oficial o en el tenant,
ni detalles de ejecución (definición de uptime, mapeo de tags, formato de reportes).

### Proyectos de referencia

| Id | Tipo | Total |
|---|---|---|
| `gloria-2026-10` | Greenfield multiaplicación y multiempresa, un stage (prd) | 140 h |
| `sunat-2026-10` | Proyecto en curso: aplicación de 5 cambios definidos | 33,5 h |
| `claro-aprov-fijo-2026-10` | Tenant existente, un flujo end-to-end con business events desde logs | 50 h |
| `cencosud-checkmk-2026-11` | Migración asistida de monitoreo de infraestructura desde Checkmk | 160 h |

`estimate.py --ref` reproduce el primero con las `cantidad_ref` del catálogo y sirve como prueba de regresión
de la línea base.

## Reglas de estimación

- Las horas salen de la línea base; no se estima de memoria.
- Cada fase se redondea a horas enteras y se prefieren números redondos.
- Handover: `floor(7 % × resto)`, mínimo 2 h. Si el consultor fija otra cifra, se usa
  `"handover_fijado_por_usuario": true`. El porcentaje nunca se muestra en el correo.
- Solo se cuenta el esfuerzo de Dynatrace Services. El del cliente (instalaciones, stacks cloud, IdP, tagging,
  credenciales, ventanas de cambio) va en la nota bajo la tabla de fases.
- Extensiones custom: 0 h, se derivan a partner y se registran como riesgo.
- **Proyecto en curso:** sin fase 1 ni handover; cada tarea usa la actividad `PC.1` y la propuesta lleva
  `"proyecto_en_curso": true`. No se proponen reportes o diagnósticos ya entregados.
- Actividad sin base en el catálogo: `PERT = (O + 4M + P) / 6`, alta como `inicial` y aviso al consultor.
- Si el total difiere mucho de un proyecto de referencia similar sin una razón del contexto, se revisan las
  cantidades.

## Estructura del correo

- **Asunto:** `<Cliente> <Iniciativa>: Estimación de esfuerzo, horas y entregables`. El script lo arma con el
  campo `cliente`; para otro asunto se usa el campo `asunto`.
- **Saludo:** `Hola @Apellido, Nombre y @Apellido, Nombre:` con menciones. Sin destinatarios: `Hola,` y
  `To: destinatario@dynatrace.com`.
- **Intro:** `Comparto la propuesta de servicios técnicos Dynatrace para <Cliente>.`

| # | Sección | Contenido |
|---|---|---|
| 1 | Resumen del contexto | Máximo 40 palabras: qué tiene el cliente y qué necesita |
| 2 | Alcance | Máximo 45 palabras; empieza con `N h de Dynatrace Services para ...` y enumera entregables con cantidades |
| 3 | Prerrequisitos para iniciar | Viñetas breves con enlace oficial cuando amerita |
| 4 | Plan, fases y estrategia | Tabla `Fase \| Estrategia y actividades a alto nivel \| Duración (h)` con total y nota del esfuerzo del cliente |
| 5 | Entregables | Tabla `Entregable \| Detalle \| Valor aportado` |
| 6 | Riesgos y mitigación | Tabla `Riesgo \| Impacto \| Mitigación breve`, solo riesgos concretos del cliente |
| 7 | No incluido | Topes, extensiones custom, migraciones y tareas del cliente |
| 8 | Supuestos de estimación | 2 o 3 viñetas |

Cierre `Regards,` sin firma (Outlook la agrega). El correo no lleva sección de preguntas ni comandos, DQL,
YAML o pasos de configuración: debe ser entendible para técnicos, negocio y ventas sin permitir que un tercero
replique la implementación.

## Scripts

Ejecútalos con `python -I` y rutas absolutas.

### `scripts/estimate.py`

Calcula las horas por fase desde la línea base.

```bash
python -I scripts/estimate.py <seleccion.json>   # estima una selección
python -I scripts/estimate.py --ref              # reproduce el proyecto de referencia (exit 1 si difiere)
```

Archivo de selección:

```json
{
  "actividades": {"F1.1": 2, "F1.2": 1, "F1.6": 1, "F3.1": 1, "F3.2": 1, "F3.3": 1,
                  "F3.21": 1, "F3.22": 1, "F5.1": 1, "F5.2": 1, "F5.3": 2, "F6.2": 3, "F6.5": 1},
  "stages": 2,
  "automatizacion": true,
  "tenants": 1,
  "factores": [],
  "handover_h": null,
  "proyecto_en_curso": false
}
```

Salida (resumida):

```text
F1       3  Entendimiento, contextualización y diseño de arquitectura
F3      15  Acompañamiento en la implementación de aplicaciones
        F3.3   x1        5  OneAgent en hosts de la aplicación (EC2, VM u on-premise, hasta ~10 hosts)
F5       6  SLO
F6       6  Dashboards
F9       2  Documentación y handover
        F9     x1        2  regla: floor(7 % × 30) = 2
TOTAL 32
```

`F3.3` da 5 h porque es `replicable-por-stage`: 4 h × 1,25 por el segundo stage con automatización.

Orden de cálculo: horas base × cantidad, factor por stage en actividades `replicable-por-stage`, factores de
ajuste por fase, factor de tenant adicional, redondeo de cada fase y, al final, handover sobre el resto.
Imprime `AVISO` para actividades `inicial` y `fuera-de-alcance`.

### `scripts/build_proposal_eml.py`

Genera el `.eml` (multipart texto y HTML con estilos en línea para Outlook) y valida la propuesta.

```bash
python -I scripts/build_proposal_eml.py <propuesta.json> <salida.eml> [--check-links]
```

Formato del texto dentro del JSON:

- Enlaces: `[texto](https://...)`.
- Celdas y detalles: string o lista de líneas. `""` agrega una línea en blanco y `"+ texto"` un sub-ítem.
- Campos opcionales: `para`, `cc`, `asunto`, `intro`, `cierre`, `nota_fases`, `handover_fijado_por_usuario`,
  `proyecto_en_curso`.

Validaciones (si hay errores, termina con código 1 y no escribe el archivo):

- Resumen de 40 palabras o menos y alcance de 45 o menos.
- El alcance menciona el total exacto (`N h`).
- Primera fase `1. Entendimiento...` y última `Documentación y handover` (salvo proyecto en curso).
- Handover según la regla o fijado por el consultor, sin porcentaje visible.
- Horas válidas por fase; aviso si hay horas no enteras o secciones vacías.
- Con `--check-links`, cada enlace responde sin error.

`assets/example-proposal.json` es la propuesta de referencia (140 h, 9 fases, 22 enlaces oficiales) y sirve
como plantilla.

## Ajustes y recalibración

- Si el consultor cambia horas, se actualizan solo esas fases, se recalcula el handover (salvo que lo fije),
  se actualiza el total del alcance y se regenera el `.eml`.
- Al cerrar una propuesta se agrega a `proyectos_referencia` con las horas finales por fase.
- Si el ajuste fue sistemático, se recalibran las `horas_base` de las actividades involucradas para que
  `estimate.py` reproduzca las horas finales, se marcan `calibrado` y se actualizan `version` y `actualizado`.
  Luego se valida con `estimate.py --ref`.
- Si el consultor envía una tabla de tareas con columnas vacías de entregables u horas, se completa con las
  mismas horas del `.eml`.

## Estructura del repositorio

```text
SKILL.md                         Instrucciones que lee Claude Code
references/
  activity-baseline.json         Línea base: fases, actividades, labels, factores, preguntas y referencias
  estimation-method.md           Cómo seleccionar actividades, aplicar factores y recalibrar
  questions-format.md            Validación de datos y formato de las preguntas mínimas
scripts/
  estimate.py                    Horas por fase desde la línea base
  build_proposal_eml.py          Genera y valida el .eml
assets/
  example-proposal.json          Propuesta de referencia (formato y redacción)
docs/
  journey-estimacion-de-servicios-v2.pdf   Presentación del journey
  images/*.drawio.png            Diagramas (PNG con el XML de draw.io embebido, editables)
  diagrams/*.drawio              Fuentes de los diagramas
```

## Consideraciones

- Los valores `inicial` (22 actividades) no están validados con una propuesta real. La skill avisa cuando
  pesan en el total; conviene revisarlos antes de enviar.
- Las consultas con `dtctl` sobre el tenant del cliente consumen DPS del cliente. La skill usa consultas
  acotadas, ventanas cortas y nunca cambia el contexto activo.
- `--check-links` hace una petición GET a cada enlace de la propuesta; requiere salida a internet.
- La skill no usa blogs, foros ni sitios de partners como respaldo principal; solo documentación oficial.
- Outlook agrega la firma al abrir el borrador; el `.eml` no la incluye.

## Presentación del journey

[docs/journey-estimacion-de-servicios-v2.pdf](docs/journey-estimacion-de-servicios-v2.pdf) explica el recorrido
de la entrevista a la versión inicial en 10 láminas: journey en 6 etapas, stack, validación de datos, tenant y
documentación oficial, estimación con la línea base y versión inicial en Outlook.

La v2 corrige las diferencias entre la presentación original (25/10/2026) y la skill actual (línea base 1.1):

| Lámina | v1 | v2 |
|---|---|---|
| 5 | La memoria guarda "preferencias y calibraciones" | La memoria guarda preferencias; las horas y la calibración viven en `activity-baseline.json` |
| 5 | Nombre de la skill truncado (`dt-custom-service-proposal`) | Nombre completo `dt-custom-service-proposal-jromero` |
| 6 | Gloria: "dev/qa/prd en un solo tenant" | Un solo tenant; alcance solo prd (como en la propuesta y la referencia) |
| 7 (notas) | La revisión con `dtctl` aparece solo en la etapa 4 | Aclara que también ocurre al validar: no se pregunta lo verificable en el tenant o en la documentación |
| 8 | 66 actividades, 15 iniciales | 73 actividades, 44 calibradas, 22 iniciales |
| 8 | 2 proyectos de referencia (Gloria, SUNAT) | 4 proyectos de referencia (Gloria, SUNAT, Claro, Cencosud) |
| 8 | Factores: legacy, terceros, datos sin validar | 6 factores; handover con mínimo de 2 h |
| 8 (notas) | - | Modo proyecto en curso (`PC.1`, sin fase 1 ni handover) |
| 4, 5, 8 | Separador "·" en los diagramas | Separadores "/" y "\|" |
