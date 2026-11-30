# dt-custom-service-proposal-jromero

Skill para Claude Code que estima esfuerzo, horas y entregables de **cualquier servicio de Dynatrace Services** y
genera la propuesta como un correo `.eml` listo para revisar en Outlook, en español o inglés. Antes de estimar, arma
el **cuestionario para la entrevista** con el cliente según el tipo de proyecto y, una vez respondido, lo usa como
punto de partida. Las horas salen de una línea base de actividades en JSON, versionada y trazable, no de la memoria
del modelo.

Presentación del journey (v3): [docs/journey-estimacion-de-servicios-v3.pdf](docs/journey-estimacion-de-servicios-v3.pdf)

| | |
|---|---|
| Versión de la skill | 3.0.0 (`SKILL.md`) |
| Línea base | 2.0, actualizada el 2026-11-30: 124 actividades en 14 fases (`references/activity-baseline.json`) |
| Tipos de proyecto | 19 (`references/project-types.json`) |
| Banco de preguntas | 59 preguntas en español e inglés (`references/question-bank.json`) |
| Idiomas de salida | Español e inglés |
| Dependencias | Python 3, solo librería estándar |

## Novedades de la 3.0

- **Cualquier tipo de servicio:** 19 tipos de proyecto (implementación, expansión, migraciones, Kubernetes, cloud,
  experiencia digital, logs, automatización, SLO, seguridad, assessment, capacitación, acompañamiento recurrente,
  GenAI, infraestructura especializada y más), cada uno con fases y actividades típicas, preguntas clave, riesgos y
  exclusiones.
- **Cuestionario de entrevista:** `questionnaire.py build` genera el cuestionario por bloques y prioridad (y un
  borrador `.eml` para enviarlo al cliente); `questionnaire.py check` lee el cuestionario respondido y decide si ya se
  puede estimar o qué preguntas mínimas faltan.
- **Línea base 2.0:** 5 fases nuevas (assessment, migración de configuraciones, seguridad de aplicaciones,
  acompañamiento recurrente y capacitación) y 51 actividades nuevas: 50 con su PERT registrado y una bolsa de horas
  fija.
- **Estimación más controlada:** selección inicial por tipo, actividades ad hoc con PERT, fases fijadas por el
  consultor, `sin_handover`, aviso cuando los valores iniciales pesan más del 30 % y comparación con la referencia del
  tipo, con salida JSON.
- **Propuesta en inglés**, campo `iniciativa` en el asunto y aviso si se usa " · " como separador.
- **Herramientas nuevas:** `catalog.py` (consulta sin leer los JSON completos) y `check_baseline.py` (integridad).
- Las 73 actividades de la línea base anterior conservan sus horas: Gloria se sigue reproduciendo en 140 h.

## Contenido

- [Qué hace](#qué-hace)
- [Cómo funciona: el journey](#cómo-funciona-el-journey)
- [Requisitos e instalación](#requisitos-e-instalación)
- [Uso](#uso)
- [Cuestionario de entrevista](#cuestionario-de-entrevista)
- [Tipos de proyecto](#tipos-de-proyecto)
- [Flujo de estimación](#flujo-de-estimación)
- [Línea base de actividades](#línea-base-de-actividades)
- [Reglas de estimación](#reglas-de-estimación)
- [Estructura del correo](#estructura-del-correo)
- [Scripts](#scripts)
- [Ajustes y recalibración](#ajustes-y-recalibración)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Consideraciones](#consideraciones)
- [Presentación del journey](#presentación-del-journey)
- [Historial de versiones](#historial-de-versiones)

## Qué hace

| Modo | Pedido típico | Entrega |
|---|---|---|
| 1. Cuestionario | "Genera el cuestionario para la entrevista con `<cliente>`" | `cuestionario-<slug>.md` y, si se pide, un `.eml` para el cliente |
| 2. Preguntas mínimas | "¿Qué preguntas hago para estimar?" o faltan datos | Máximo 8 preguntas, solo lo que cambia horas |
| 3. Estimación y propuesta | "Estima ...", "estima con el cuestionario respondido" | `propuesta-servicios-dynatrace-<slug>.eml` |
| 4. Ajustes y cierre | "Baja la fase 3 a 40 h", "cierra la propuesta" | EML regenerado o línea base recalibrada |

En la estimación la skill:

1. Toma el contexto (o el cuestionario respondido) y lo clasifica en 1 a 3 tipos de proyecto.
2. Revisa si están los datos que cambian horas. Si falta alguno, responde **solo** con las preguntas mínimas y no
   estima. Genera con supuestos únicamente si el consultor lo pide de forma explícita.
3. Revisa el tenant del cliente en solo lectura con `dtctl`, cuando hay un contexto configurado, y coteja versiones,
   fin de soporte y prerrequisitos en la documentación oficial de Dynatrace.
4. Parte de las actividades típicas del tipo, ajusta cantidades y calcula las horas por fase con `estimate.py`.
5. Redacta la propuesta y genera el `.eml` con `build_proposal_eml.py`, que valida totales, límites de palabras,
   la regla de handover y los enlaces.
6. Responde con la tabla `Fase | h`, el total, la ruta del `.eml`, los hallazgos y los avisos de valores iniciales.

Lo que **no** hace:

- No envía correos. Los `.eml` quedan como borrador (`X-Unsent: 1`) para que el consultor los revise.
- No suma el esfuerzo del cliente; lo describe en una nota bajo la tabla de fases.
- No estima extensiones custom: van con 0 h, se derivan a partner y se registran como riesgo.
- No reemplaza la decisión del consultor sobre las horas finales.

## Cómo funciona: el journey

![Journey de la entrevista a la versión inicial](docs/images/journey.drawio.png)

| Etapa | Quién | Resultado |
|---|---|---|
| 1. Entrevista | Cliente / consultor, con el cuestionario de la skill | Cuestionario respondido |
| 2. Contexto | Consultor / Claude | Contexto estructurado y tipo de proyecto |
| 3. Validar datos | Claude / skill | Preguntas mínimas o luz verde |
| 4. Tenant y documentación | Claude / dtctl / docs | Riesgos y prerrequisitos con fuente oficial |
| 5. Estimar | Claude / línea base | Horas por fase trazables |
| 6. Versión inicial | Claude / consultor | Propuesta `.eml` lista para Outlook, en español o inglés |

Si faltan datos, el flujo vuelve a la entrevista con las preguntas mínimas. Los ajustes del consultor sobre la
versión inicial alimentan la recalibración de la línea base.

![Stack: VS Code, Claude Code, skill y dtctl](docs/images/stack.drawio.png)

- **VS Code + Claude Code:** workspace y agente.
- **AGENTS.md / CLAUDE.md:** contexto `dtctl` por cliente y skills a priorizar.
- **Memoria de Claude Code:** preferencias y forma de trabajo del consultor.
- **Esta skill:** reglas (`SKILL.md`), línea base, tipos de proyecto, banco de preguntas y scripts.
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

Verificación (debe terminar en `OK` y reproducir `gloria-2026-10` en 140 h):

```bash
cd ~/.claude/skills/dt-custom-service-proposal-jromero
python -I scripts/check_baseline.py
```

## Uso

Invócala con `/dt-custom-service-proposal-jromero` o con un pedido en lenguaje natural. Claude la carga cuando
detecta frases como "estimación de servicios", "propuesta de servicios", "cotizar horas", "cuestionario para la
entrevista", "preguntas para el levantamiento" o "qué preguntar para estimar".

| Pedido | Qué hace la skill |
|---|---|
| "Prepárame el cuestionario para la entrevista con `<cliente>`: quieren migrar de Zabbix y medir pagos" | Clasifica (migración + negocio) y genera el cuestionario con lo ya sabido marcado para confirmar |
| "Mándale las preguntas al cliente antes de la sesión" | Genera también el `.eml` con las preguntas, sin datos internos |
| "Ya hice la entrevista, estas son mis notas: ..." | Completa las líneas `R:` del cuestionario, ejecuta `check` y estima si no faltan P1 |
| "Estima los servicios para `<cliente>` con este contexto: ..." | Valida, estima y genera el `.eml`, o devuelve las preguntas mínimas |
| "Hazla en inglés" | Genera la propuesta con `"idioma": "en"` |
| "Genera con supuestos lo que falte" | Estima y registra cada dato faltante como supuesto en la sección 8 |
| "Baja la fase 3 a 40 h y regenera" | Fija esa fase, recalcula el handover y el total y regenera el `.eml` |
| "Cierra la propuesta" | Agrega el proyecto a `proyectos_referencia` y, si el ajuste fue sistemático, recalibra |

## Cuestionario de entrevista

El cuestionario prepara la sesión de levantamiento y, una vez respondido, es la entrada de la estimación. Sale del
banco de preguntas filtrado por los tipos de proyecto: las preguntas clave del tipo suben a prioridad 1.

| Prioridad | Significado |
|---|---|
| P1 | Cambia horas. Sin ella no se estima. |
| P2 | Cambia horas. Si falta, va como supuesto. |
| P3 y P4 | Ayudan a redactar riesgos, supuestos y prerrequisitos. |

Entrada (ver `assets/example-questionnaire.json`):

```json
{
  "cliente": "Cliente Ejemplo",
  "iniciativa": "Migración desde Zabbix",
  "tipos_proyecto": ["migracion-herramienta", "observabilidad-negocio"],
  "idioma": "es",
  "nivel": "completo",
  "conocido": {"q.herramienta_origen": "Zabbix 6.0: unos 300 servidores", "q.stages": "prd y qa"},
  "excluir": ["q.ia"],
  "para": [{"nombre": "Apellido, Nombre", "email": "nombre.apellido@cliente-ejemplo.com"}]
}
```

```bash
python -I scripts/questionnaire.py build entrada.json cuestionario-cliente.md --eml cuestionario-cliente.eml
```

Extracto del `.md` generado (35 preguntas en 8 bloques para el ejemplo):

```text
## C. Aplicaciones y componentes

**C1. ¿Cuántas aplicaciones se implementan en este servicio y de qué tipo?** `P1` `q.apps`
_Formato: lista. Afecta: F1.1, F3.\*_
R:

**C2. Por aplicación, ¿qué componentes y cuántos (hosts, funciones, clústeres, bases de datos, SAP)?** `P1` `q.componentes`
_Formato: lista. Afecta: F1.4, F2.1, F3.\*_
R:
```

- El `.md` es para el consultor: código, prioridad, id, formato y actividades que afecta. Al final, "Notas de la
  entrevista".
- El `.eml` es para el cliente: abre con "Lo que entendemos hasta ahora (por favor confirmar)" y sigue con las
  preguntas pendientes por bloque, sin datos internos y con las P1 marcadas con `*`.
- Lo que el contexto ya responde llega prellenado y marcado `(confirmar)`.
- Si el consultor entrega notas, un acta o la transcripción, Claude completa las líneas `R:` sin inventar.

Después de la entrevista:

```bash
python -I scripts/questionnaire.py check cuestionario-cliente.md --json respuestas-cliente.json
```

```text
Respondidas 13 de 35 | Pendientes: P1 0, P2 12, P3 o más 10 | Por confirmar: 3
Decisión: LISTO PARA ESTIMAR. Usar las respuestas como contexto (paso 1 de la estimación); las P2 pendientes van como supuestos.
```

Si quedan P1 pendientes, `check` imprime las preguntas mínimas (máximo 8) listas para responder al consultor.

## Tipos de proyecto

| Id | Tipo | Fases típicas | Referencia |
|---|---|---|---|
| `implementacion-greenfield` | Implementación inicial | F1 F2 F3 F4 F5 F6 F7 F8 F9 | Gloria, 140 h |
| `expansion-aplicaciones` | Expansión a nuevas aplicaciones | F1 F3 F5 F6 F8 F9 | - |
| `proyecto-en-curso` | Proyecto en curso (sin fase 1 ni handover) | PC | SUNAT, 33,5 h |
| `observabilidad-negocio` | Observabilidad de negocio | F1 F3 F5 F6 F7 F9 | Claro, 50 h |
| `migracion-herramienta` | Migración desde otra herramienta | F1 F3 F10 F6 F8 F9 | Cencosud, 160 h |
| `migracion-classic` | Migración Classic a la plataforma actual | F1 F10 F6 F8 F13 F9 | - |
| `migracion-managed-saas` | Migración Managed a SaaS | F1 F2 F10 F4 F9 | - |
| `kubernetes-cloud-native` | Kubernetes y cloud native | F1 F2 F3 F4 F5 F6 F8 F9 | - |
| `cloud-observabilidad` | Observabilidad cloud (AWS, Azure, GCP) | F1 F2 F3 F6 F8 F9 | - |
| `experiencia-digital` | RUM, Session Replay y sintéticos | F1 F2 F3 F5 F6 F8 F9 | - |
| `logs-openpipeline` | Logs y OpenPipeline | F1 F2 F3 F6 F8 F9 | - |
| `automatizacion-aiops` | Automatización y AIOps | F1 F2 F4 F8 F9 | - |
| `slo-sre` | SLO y SRE | F1 F5 F6 F8 F9 | - |
| `seguridad-aplicaciones` | Seguridad de aplicaciones | F1 F12 F6 F8 F9 | - |
| `assessment-optimizacion` | Assessment y optimización | F1 F11 F9 | - |
| `capacitacion` | Capacitación y habilitación (sin handover) | F1 F7 F13 | - |
| `acompanamiento-recurrente` | Acompañamiento recurrente (sin handover) | F1 F14 | - |
| `genai-observabilidad` | Observabilidad de IA generativa | F1 F3 F5 F6 F8 F9 | - |
| `infraestructura-especializada` | Red, mainframe, VMware, SAP y extensiones | F1 F2 F3 F6 F8 F9 | - |

Un pedido puede combinar tipos; el primero es el principal. `python -I scripts/catalog.py tipo <id>` muestra las
actividades típicas, las preguntas clave, los riesgos y las exclusiones de cada uno.

## Flujo de estimación

| Paso | Qué hace | Notas |
|---|---|---|
| 1. Extraer | Toma del contexto o de `respuestas-<slug>.json` cliente, objetivo, aplicaciones, componentes, versiones, stages, tenant, cloud, IdP, integraciones, entregables, restricciones e idioma | - |
| 2. Clasificar | Elige 1 a 3 tipos de proyecto | El primero es el principal |
| 3. Validar | Cruza el contexto con los `datos_requeridos` de cada actividad. Con contexto `dtctl`, revisa el tenant en solo lectura | Las consultas consumen DPS del cliente: ventanas cortas |
| 4. Decidir | Datos completos: continúa. Faltan datos que cambian horas: solo preguntas. Pedido explícito de supuestos: continúa y los registra | Sin estimación ni `.eml` mientras falten datos |
| 5. Cotejar | Verifica versiones, prerrequisitos y límites en docs.dynatrace.com, Dynatrace Hub y repositorios oficiales | Lo que no se valida pasa a prerrequisito o riesgo |
| 6. Estimar | Parte de `catalog.py tipo <id> --seleccion`, ajusta cantidades y ejecuta `estimate.py` | Actividad sin base: PERT en `actividades_nuevas` |
| 7. Redactar | Escribe la propuesta en JSON según `references/proposal-writing.md` | Español o inglés |
| 8. Generar | Ejecuta `build_proposal_eml.py ... --check-links` | Corrige y regenera hasta que no haya errores |
| 9. Responder | Tabla `Fase \| h`, total, ruta del `.eml`, hallazgos y avisos | Avisa si los valores iniciales pesan en el total |

![Cómo decide la skill antes de estimar](docs/images/validacion.drawio.png)

## Línea base de actividades

`references/activity-baseline.json` es la única fuente de horas. Su estructura es
`fases[] > tipos_actividad[] > actividades[]`. Cada actividad tiene `horas_base` por `unidad`, `cantidad_ref`,
`dominio`, `consideraciones`, `calibracion`, `datos_requeridos` y, si salió de un PERT, `pert: {o, m, p}`.

![Ejemplo: fase de dashboards](docs/images/linea-base.drawio.png)

### Fases

| Fase | Nombre | Actividades | Entregable de la fase |
|---|---|---|---|
| F1 | Entendimiento, contextualización y diseño de arquitectura | 12 | Lineamientos técnicos y arquitectura (PDF) |
| F11 | Assessment y optimización | 7 | Informe de assessment con hallazgos y hoja de ruta (PDF) |
| F2 | Configuración inicial del tenant | 14 | Tenant con configuración inicial |
| F3 | Acompañamiento en la implementación de aplicaciones | 36 | Procedimiento de implementación por tipo de aplicación (PDF) |
| F10 | Migración de configuraciones y contenido | 10 | Configuraciones y contenido migrados, con matriz de paridad |
| F4 | Templates y estrategia de automatización | 6 | Artefactos de automatización |
| F5 | SLO | 5 | SLO base como plantilla y SLO aplicados |
| F6 | Dashboards | 6 | Dashboards |
| F7 | RCA | 4 | Notebooks de análisis de problemas y guía de análisis asistido |
| F8 | Workflows | 9 | Workflows y alertas |
| F12 | Seguridad de aplicaciones | 5 | Capacidades de seguridad habilitadas y reglas de priorización |
| F14 | Acompañamiento recurrente | 3 | Backlog atendido e informe mensual |
| F13 | Capacitación y habilitación | 3 | Sesiones de capacitación y guía de apoyo |
| F9 | Documentación y handover | 3 | Sesiones de transferencia, índice de entregables y acta de cierre |
| PC | Aplicación de cambios (proyecto en curso) | 1 | Cada tarea incluye verificación y traspaso |
| | **Total** | **124** | |

F1 y F9 son obligatorias, salvo en proyectos en curso (sin ambas) y en capacitación pura o acompañamiento recurrente
(sin handover).

### Estado de calibración

| Estado | Significado | Actividades |
|---|---|---|
| `calibrado` | Validado por el consultor en una propuesta real | 44 |
| `metodo-previo` | Ratio del método anterior, vigente hasta recalibrar | 7 |
| `inicial` | Valor de partida con PERT; `estimate.py` avisa cuando pesa más del 30 % | 72 |
| `fijo` | Bolsa de horas acordada con el cliente | 1 |
| **Total** | | **124** |

### Labels

- `tipo_actividad`: taller, diseño, diagnóstico, configuración, acompañamiento, construcción, automatización,
  documentación, validación, transferencia y coordinación.
- `dominio`: 35 dominios (plataforma, acceso-iam, datos-openpipeline, infra-hosts, cloud-aws, cloud-azure, cloud-gcp,
  kubernetes, slo, dashboards, workflows, iac, migracion, seguridad, mainframe, red, genai-observabilidad, capacitacion,
  entre otros).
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

Los factores solo se aplican si el contexto los justifica.

### Proyectos de referencia

| Id | Tipo de proyecto | Descripción | Total |
|---|---|---|---|
| `gloria-2026-10` | `implementacion-greenfield` | Greenfield multiaplicación y multiempresa, un stage (prd) | 140 h |
| `sunat-2026-10` | `proyecto-en-curso` | Aplicación de 5 cambios definidos | 33,5 h |
| `claro-aprov-fijo-2026-10` | `observabilidad-negocio` | Tenant existente, un flujo end-to-end con business events desde logs | 50 h |
| `cencosud-checkmk-2026-11` | `migracion-herramienta` | Migración asistida de monitoreo de infraestructura desde Checkmk | 160 h |

`estimate.py` compara cada estimación con las referencias de sus tipos y avisa si el total se aleja más del 40 % de la
del tipo principal. `--ref` reproduce el primer proyecto como prueba de regresión.

## Reglas de estimación

- Las horas salen de la línea base (o de un PERT registrado); no se estima de memoria.
- Cada fase se redondea a horas enteras y se prefieren números redondos.
- Handover: `floor(7 % × resto)`, mínimo 2 h. Si el consultor fija otra cifra, se respeta. El porcentaje nunca se
  muestra en el correo.
- Solo se cuenta el esfuerzo de Dynatrace Services. El del cliente (instalaciones, stacks cloud, IdP, tagging,
  credenciales, ventanas de cambio) va en la nota bajo la tabla de fases.
- Extensiones custom: 0 h, se derivan a partner y se registran como riesgo.
- **Proyecto en curso:** sin fase 1 ni handover; cada tarea usa la actividad `PC.1`.
- **Capacitación pura o acompañamiento recurrente:** `"sin_handover": true`. La bolsa de horas usa las horas acordadas.
- Actividad sin base en el catálogo: `PERT = (O + 4M + P) / 6` en `actividades_nuevas`; si se repite, pasa al catálogo
  como `inicial`.
- Peso de valores `inicial` mayor al 30 %, o diferencia mayor al 40 % con la referencia del tipo principal: revisar
  cantidades y avisarlo al consultor.

## Estructura del correo

| Parte | Español | Inglés |
|---|---|---|
| Asunto | `<Cliente> <Iniciativa>: Estimación de esfuerzo, horas y entregables` | `<Client> <Initiative>: Effort, hours and deliverables estimate` |
| Saludo | `Hola @Apellido, Nombre y @Apellido, Nombre:` | `Hi @Last, First and @Last, First,` |
| 1 | Resumen del contexto (máximo 40 palabras) | Context summary |
| 2 | Alcance (máximo 45 palabras, empieza con el total) | Scope |
| 3 | Prerrequisitos para iniciar | Prerequisites |
| 4 | Plan, fases y estrategia, con total y nota del esfuerzo del cliente | Plan, phases and strategy |
| 5 | Entregables | Deliverables |
| 6 | Riesgos y mitigación | Risks and mitigation |
| 7 | No incluido | Out of scope |
| 8 | Supuestos de estimación | Estimation assumptions |
| Cierre | `Regards,` (Outlook agrega la firma) | `Regards,` |

El correo no lleva preguntas, comandos, DQL, YAML ni pasos de configuración: debe ser entendible para técnicos,
negocio y ventas sin permitir que un tercero replique la implementación. Las reglas completas de redacción están en
`references/proposal-writing.md`.

## Scripts

Ejecútalos con `python -I` y rutas absolutas. Los archivos de trabajo van en el directorio de trabajo, no en la skill.

### `scripts/catalog.py`

Consulta la línea base, los tipos y el banco de preguntas sin leer los JSON completos.

```bash
python -I scripts/catalog.py tipos                          # tipos de proyecto con sus señales
python -I scripts/catalog.py tipo migracion-classic         # fases, actividades típicas, preguntas, riesgos
python -I scripts/catalog.py tipo migracion-classic --seleccion > seleccion.json   # selección inicial
python -I scripts/catalog.py fase F10                       # actividades de una fase
python -I scripts/catalog.py actividad F12.2                # detalle y datos requeridos
python -I scripts/catalog.py buscar kubernetes              # búsqueda en el catálogo
python -I scripts/catalog.py preguntas --tipo capacitacion --minimas
python -I scripts/catalog.py factores                       # también: referencias, fases, stats
```

### `scripts/questionnaire.py`

```bash
python -I scripts/questionnaire.py build <entrada.json> <cuestionario.md> [--eml <cuestionario.eml>]
python -I scripts/questionnaire.py check <cuestionario.md> [--json <respuestas.json>]
```

Ver [Cuestionario de entrevista](#cuestionario-de-entrevista).

### `scripts/estimate.py`

```bash
python -I scripts/estimate.py <seleccion.json> [--json]
python -I scripts/estimate.py --ref
```

Selección (solo `actividades` es obligatorio; ejemplo completo en `assets/example-selection.json`):

```json
{
  "tipo_proyecto": ["migracion-herramienta", "observabilidad-negocio"],
  "actividades": {"F1.1": 3, "F1.7": 1, "F3.23": 1, "F3.24": 4, "F10.7": 3, "F5.5": 2, "F6.2": 4},
  "actividades_nuevas": [{"id": "N.1", "fase": "F3", "nombre": "...", "unidad": "oleada", "cantidad": 4,
                          "o": 0.5, "m": 1, "p": 2}],
  "stages": 2, "automatizacion": true, "tenants": 1, "factores": [],
  "fijar_fases": {}, "handover_h": null, "proyecto_en_curso": false, "sin_handover": false
}
```

Salida resumida del ejemplo:

```text
Tipo: migracion-herramienta (Migración desde otra herramienta), observabilidad-negocio (Observabilidad de negocio)
F1      12  Entendimiento, contextualización y diseño de arquitectura
F3      47  Acompañamiento en la implementación de aplicaciones
F10     13  Migración de configuraciones y contenido
F5       6  SLO
F6       7  Dashboards
F7       4  RCA
F8      16  Workflows
F9       7  Documentación y handover
TOTAL 112
Peso de valores 'inicial': 51.4 % de las horas de actividades
Referencia cencosud-checkmk-2026-11 (160 h): -30 %. Por fase (esta/ref): F1 12/22 | F10 13/0 | F3 47/92 | ...
AVISO: El 51 % de las horas de actividades sale de valores 'inicial' (límite 30 %): revisar cantidades y avisarlo al consultor
```

Orden de cálculo: horas base × cantidad, factor por stage en actividades `replicable-por-stage`, factores de ajuste
por fase, factor de tenant adicional, redondeo de cada fase, fases fijadas por el consultor y, al final, handover
sobre el resto.

### `scripts/build_proposal_eml.py`

Genera el `.eml` (multipart texto y HTML con estilos en línea para Outlook) y valida la propuesta.

```bash
python -I scripts/build_proposal_eml.py <propuesta.json> <salida.eml> [--check-links]
```

- Enlaces: `[texto](https://...)`. Celdas: string o lista de líneas; `""` agrega una línea en blanco y `"+ texto"`
  un sub-ítem.
- Campos opcionales: `idioma` (`es`/`en`), `iniciativa`, `para`, `cc`, `asunto`, `intro`, `cierre`, `nota_fases`,
  `handover_fijado_por_usuario`, `proyecto_en_curso`, `sin_handover`.
- Si hay errores (palabras, total en el alcance, primera y última fase, handover, horas, enlaces), termina con código
  1 y no escribe el archivo.

`assets/example-proposal.json` es la propuesta de referencia (140 h, 9 fases, 22 enlaces oficiales).

### `scripts/check_baseline.py`

```bash
python -I scripts/check_baseline.py
```

Revisa ids únicos, labels definidos, PERT consistente con `horas_base`, preguntas y actividades referenciadas, tipos de
proyecto y proyectos de referencia, y reproduce `gloria-2026-10`. Correrlo después de cada recalibración o alta.

## Ajustes y recalibración

- Si el consultor cambia horas, se fijan con `fijar_fases`, se recalcula el handover (salvo que lo fije), se
  actualiza el total del alcance y se regenera el `.eml`.
- Al cerrar una propuesta se agrega a `proyectos_referencia` con su `tipo_proyecto` y las horas finales por fase.
- Si el ajuste fue sistemático, se recalibran las `horas_base` de las actividades involucradas, se marcan
  `calibrado` y se valida con `check_baseline.py`.
- Una actividad nueva que se repite pasa al catálogo como `inicial`, con su `pert` y sus `datos_requeridos`.
- Si el consultor envía una tabla de tareas con columnas vacías de entregables u horas, se completa con las mismas
  horas del `.eml`.

## Estructura del repositorio

```text
SKILL.md                          Instrucciones que lee Claude Code
references/
  activity-baseline.json          Línea base: fases, actividades, labels, factores y referencias
  project-types.json              19 tipos de proyecto
  question-bank.json              Banco de 59 preguntas (es/en) por bloque y prioridad
  questionnaire.md                Cuestionario de entrevista: generar, completar y leer
  questions-format.md             Validación de datos y preguntas mínimas
  estimation-method.md            Selección de actividades, factores, PERT y recalibración
  proposal-writing.md             Estructura y redacción del correo (es/en)
scripts/
  catalog.py                      Consulta del catálogo y selección inicial por tipo
  questionnaire.py                Genera y lee el cuestionario
  estimate.py                     Horas por fase, peso de valores iniciales y comparación
  build_proposal_eml.py           Genera y valida el .eml
  check_baseline.py               Integridad de los JSON y prueba de regresión
assets/
  example-proposal.json           Propuesta de referencia
  example-questionnaire.json      Entrada de ejemplo del cuestionario (cliente ficticio)
  example-selection.json          Selección de ejemplo para estimate.py (cliente ficticio)
docs/
  journey-estimacion-de-servicios-v3.pdf   Presentación del journey
  images/*.drawio.png             Diagramas (PNG con el XML de draw.io embebido, editables)
  diagrams/*.drawio               Fuentes de los diagramas
```

## Consideraciones

- 72 actividades están en calibración `inicial`: 22 vienen de propuestas anteriores y 50 son nuevas en la 2.0, con
  PERT propuesto para cubrir más tipos de servicio. Son un punto de partida razonable, no valores validados: la
  skill avisa cuando pesan en el total y conviene calibrarlos con las primeras propuestas reales de cada tipo.
- Las consultas con `dtctl` sobre el tenant del cliente consumen DPS del cliente. La skill usa consultas acotadas,
  ventanas cortas y nunca cambia el contexto activo.
- `--check-links` hace una petición GET a cada enlace de la propuesta; requiere salida a internet.
- La skill no usa blogs, foros ni sitios de partners como respaldo principal; solo documentación oficial.
- Outlook agrega la firma al abrir el borrador; los `.eml` no la incluyen.

## Presentación del journey

[docs/journey-estimacion-de-servicios-v3.pdf](docs/journey-estimacion-de-servicios-v3.pdf) explica el recorrido de la
entrevista a la versión inicial en 11 láminas: journey en 6 etapas, stack, cuestionario de la entrevista, validación
de datos, tenant y documentación oficial, estimación con la línea base y versión inicial en Outlook.

Cambios de la v3 (skill 3.0.0):

| Lámina | v2 | v3 |
|---|---|---|
| 4 | La entrevista produce "contexto del cliente en notas" | La skill genera el cuestionario según el tipo de proyecto; resultado: cuestionario respondido. Las etapas 2, 3, 5 y 6 reflejan clasificación, respuestas P1, comparación con referencias e idioma |
| 5 | Skill con línea base y dos scripts | Línea base, 19 tipos, 59 preguntas y los scripts del cuestionario y del catálogo |
| 6 (nueva) | - | "Etapa 1: el cuestionario de la entrevista": entradas, salidas y los 19 tipos agrupados |
| 9 | 73 actividades, 22 iniciales | 124 actividades en 14 fases, 44 calibradas, 72 iniciales con PERT |
| 10 | Estructura del correo | Estructura del correo en español o inglés |

Cambios de la v2 (skill 2.0.0), frente a la presentación original del 25/10/2026: memoria frente a calibración,
nombre completo de la skill, alcance de Gloria solo en prd, uso de `dtctl` al validar, cifras de la línea base 1.1,
factores y handover con mínimo de 2 h, y separadores "/" y "|" en los diagramas.

## Historial de versiones

| Skill | Línea base | Cambios |
|---|---|---|
| 3.0.0 | 2.0 (2026-11-30) | Cualquier tipo de servicio (19 tipos), cuestionario de entrevista, 124 actividades, propuesta en inglés, `catalog.py`, `questionnaire.py`, `check_baseline.py`, presentación v3 |
| 2.0.0 | 1.1 (2026-11-04) | 73 actividades y 4 proyectos de referencia; primera publicación del repositorio con README y presentación v2 |
