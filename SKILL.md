---
name: dt-custom-service-proposal-jromero
description: Estima esfuerzo, horas y entregables de cualquier servicio de Dynatrace Services (implementación, expansión, migraciones desde otra herramienta, Classic o Managed, Kubernetes, cloud, experiencia digital, logs, automatización, SLO, seguridad, assessment, capacitación, acompañamiento recurrente, GenAI o infraestructura especializada) y genera la propuesta como EML con el formato Outlook de Jose Romero. También genera el cuestionario para la entrevista según el tipo de proyecto y, ya respondido, lo usa como punto de partida de la estimación. Si faltan datos que cambian horas, responde solo con las preguntas mínimas, salvo que el usuario pida proceder con supuestos. Las horas salen de una línea base JSON. Todo en español. Úsala para "estimación de servicios", "propuesta de servicios", "cotizar horas", "cuestionario para la entrevista", "preguntas para el levantamiento" o "qué preguntar para estimar".
version: 3.0.0
language: es
---

# dt-custom-service-proposal-jromero

## Objetivo
Estimar cualquier servicio de Dynatrace Services con una línea base trazable y entregar un correo de propuesta breve,
entendible para técnicos, negocio y ventas, sin exponer un procedimiento que un partner pueda replicar. Antes de
estimar, ayudar a levantar la información con un cuestionario de entrevista hecho para el tipo de proyecto.

**Idioma:** todo lo que entra y sale de la skill está en español: cuestionarios, preguntas, respuestas al usuario,
propuestas, archivos JSON de trabajo, comandos y mensajes de los scripts. El único texto fijo en inglés es el cierre
`Regards,`, que es el formato habitual de los correos de Jose Romero.

## Modos
| Pedido | Modo | Entrega |
|---|---|---|
| "Genera el cuestionario para la entrevista", "qué le pregunto al cliente en el levantamiento" | 1. Cuestionario | `cuestionario-<slug>.md` y, si lo pide, `.eml` para el cliente |
| "Qué preguntas hago para estimar", o faltan datos al estimar | 2. Preguntas mínimas | Listado de máximo 8 preguntas |
| "Estima ...", "estima con el cuestionario respondido" | 3. Estimación y propuesta | `propuesta-servicios-dynatrace-<slug>.eml` |
| "Baja la fase 3 a 40 h", "cierra la propuesta" | 4. Ajustes y cierre | EML regenerado o línea base recalibrada |

## Archivos
| Archivo | Uso |
|---|---|
| `references/activity-baseline.json` | Línea base: fases > tipos > actividades con horas, labels, stages, factores y proyectos de referencia. Única fuente de horas. No leerla completa: usar `catalog.py`. |
| `references/project-types.json` | 19 tipos de proyecto: fases y actividades típicas, preguntas clave, bloques del cuestionario, opciones, riesgos, exclusiones y referencias. |
| `references/question-bank.json` | Banco de preguntas por bloque, con prioridad, formato y actividades que afectan. |
| `references/questionnaire.md` | Cómo generar, completar y revisar el cuestionario de entrevista. |
| `references/questions-format.md` | Validación de datos y formato de las preguntas mínimas. |
| `references/estimation-method.md` | Selección de actividades, factores, PERT, comparación y recalibración. |
| `references/proposal-writing.md` | Estructura y redacción del correo de propuesta. |
| `scripts/catalog.py` | Consulta tipos, fases, actividades, preguntas, factores y referencias; arma la selección inicial de un tipo. |
| `scripts/questionnaire.py` | `generar` crea el cuestionario (.md y .eml); `revisar` lee el respondido y decide si se puede estimar. |
| `scripts/estimate.py` | Horas por fase, peso de valores iniciales y comparación con referencias. `--referencia` reproduce la referencia. |
| `scripts/build_proposal_eml.py` | Genera el EML y valida horas, palabras, handover y enlaces (`--validar-enlaces`). |
| `scripts/check_baseline.py` | Valida la integridad de los tres JSON después de cualquier cambio. |
| `assets/example-proposal.json` | Propuesta de referencia: formato, partes y redacción esperadas. |
| `assets/example-questionnaire.json` / `example-selection.json` | Entradas de ejemplo para el cuestionario y la estimación. |

Ejecutar los scripts con `python -I` y rutas absolutas. Los archivos de trabajo (entradas JSON, cuestionarios,
selecciones) van en el directorio de trabajo, nunca dentro de la skill.

## Clasificar el proyecto (todos los modos)
- Elegir 1 a 3 tipos de `project-types.json` según el contexto (`catalog.py tipos` muestra señales). El primero es el
  principal; los demás aportan actividades y preguntas. Si el tipo no se deduce, es la primera pregunta.
- `catalog.py tipo <id>` da fases, actividades típicas, preguntas clave, riesgos y exclusiones del tipo.
- Opciones del tipo: `proyecto_en_curso` (sin fase 1 ni handover, `PC.1` por tarea) y `sin_handover` (capacitación
  pura y acompañamiento recurrente).

## Modo 1: cuestionario de entrevista
Ver `references/questionnaire.md`.
1. Extraer del contexto cliente, iniciativa, tipos y lo que ya se sabe (`conocido`: id de pregunta > respuesta).
2. Escribir la entrada con la forma de `assets/example-questionnaire.json` y ejecutar
   `questionnaire.py generar <entrada.json> cuestionario-<slug>.md`. Agregar `--eml cuestionario-<slug>.eml` solo si el
   usuario quiere enviarlo al cliente. `nivel: "esencial"` deja solo prioridad 1 y 2.
3. Responder con la ruta, las preguntas por prioridad y lo que vino del contexto. No estimar todavía.
4. Después de la entrevista: si el usuario entrega notas o la transcripción, completar las líneas `R:` del cuestionario
   con lo que digan y marcar lo dudoso con `(confirmar)`. Luego `questionnaire.py revisar <cuestionario.md> --json
   respuestas-<slug>.json`.
   - P1 pendientes: modo 2 con las preguntas mínimas que imprime `revisar`.
   - Sin P1 pendientes: modo 3 con `respuestas-<slug>.json` como contexto. Las P2 pendientes van como supuestos.

## Modo 2: preguntas mínimas
Ver `references/questions-format.md`. Solo lo que falta y cambia horas, máximo 8, una línea cada una, sin estimar ni
generar el EML. `catalog.py preguntas --tipo <id> --minimas` da el catálogo del tipo.

## Modo 3: estimación y propuesta (flujo obligatorio)
1. **Extraer** del contexto o de `respuestas-<slug>.json`: cliente e iniciativa, objetivo, aplicaciones y componentes
   con cantidades, versiones, stages, tenant, cuentas cloud, IdP, integraciones, entregables con cantidades,
   restricciones y aprobadores.
2. **Clasificar** en tipos de proyecto.
3. **Validar** los `datos_requeridos` de las actividades que aplican (`catalog.py actividad <id>`). Si existe un
   contexto `dtctl` del cliente (`dtctl config get-contexts`, p. ej. `<cliente>_prod`), revisar el tenant en solo
   lectura con consultas acotadas y ventanas cortas, porque consumen DPS del cliente. No cambiar el contexto activo.
4. **Decidir:**
   - Faltan datos que cambian horas: modo 2. No estimar ni generar el EML.
   - El usuario pidió **explícitamente** proceder con supuestos ("genera con supuestos", "asume lo que falte"):
     continuar y registrar cada supuesto en la sección 8.
   - Datos completos: continuar.
5. **Cotejar** versiones, prerrequisitos y límites en documentación oficial vigente (docs.dynatrace.com, Dynatrace Hub,
   repositorios oficiales). Verificar cada enlace. Lo que no se pueda validar va como prerrequisito o riesgo. No usar
   blogs, foros ni partners como respaldo principal.
6. **Estimar** (ver `references/estimation-method.md`): partir de `catalog.py tipo <principal> --seleccion`, ajustar
   cantidades al contexto, agregar actividades de los tipos complementarios (`catalog.py buscar <texto>`), quitar lo que
   no aplica y ejecutar `estimate.py <seleccion.json>`. Actividad sin base: `actividades_nuevas` con PERT. Revisar los
   avisos: peso de valores `inicial` mayor al 30 % y diferencia mayor al 40 % con la referencia del tipo principal.
7. **Redactar** la propuesta en JSON con la forma de `assets/example-proposal.json`, siguiendo
   `references/proposal-writing.md`.
8. **Generar:** `build_proposal_eml.py <propuesta.json> propuesta-servicios-dynatrace-<slug>.eml --validar-enlaces`. Si
   hay errores, corregir y regenerar.
9. **Responder** con la tabla `Fase | h`, el total, la ruta del EML, los hallazgos que cambiaron el riesgo y el aviso de
   valores `inicial` cuando pesan en el total.

## Reglas de estimación
- Las horas salen de `references/activity-baseline.json` (o de un PERT registrado); no estimar de memoria.
- Horas enteras por fase; preferir números redondos.
- Handover: 7 % del resto redondeado hacia abajo, mínimo 2 h. Si el usuario fija otra cifra: `handover_h` en la
  selección y `"handover_fijado_por_usuario": true` en la propuesta.
- Solo se cuenta el esfuerzo de Dynatrace Services; el del cliente va en la nota bajo la tabla de fases.
- Extensiones custom: 0 h, se derivan a partner y se registran como riesgo por falta de soporte oficial de marca.
- **Proyecto en curso:** sin fase 1 ni handover, `PC.1` por tarea y `"proyecto_en_curso": true`. No proponer reportes o
  diagnósticos ya entregados.
- **Capacitación pura o acompañamiento recurrente:** `"sin_handover": true`. La bolsa de horas (`F14.2`, calibración
  `fijo`) usa las horas acordadas.
- Stages adicionales y un tenant por stage: `stages`, `automatizacion` y `tenants` en la selección.
- Factores (`FA.*`) solo si el contexto los justifica; cada uno se explica en supuestos o riesgos.
- Si el usuario envía una tabla de tareas con columnas de entregables u horas vacías, llenarla con las mismas horas del EML.

## Modo 4: ajustes y cierre
- Si el usuario cambia horas, fijarlas con `fijar_fases`, recalcular el handover con la regla (salvo que lo fije),
  actualizar el total del alcance y regenerar.
- Al cerrar una propuesta, agregarla a `proyectos_referencia` con su `tipo_proyecto`. Si el ajuste fue sistemático,
  recalibrar `horas_base` de esas actividades, marcarlas `calibrado`, registrar el cambio y validar con
  `check_baseline.py`. Informar qué cambió en la línea base.
- Una actividad nueva que se repite pasa al catálogo con `calibracion: "inicial"`, su `pert` y `datos_requeridos`.

## Control de calidad
Los scripts validan los puntos marcados con ✔.
- ✔ Resumen ≤ 40 palabras, alcance ≤ 45 palabras y alcance con el total exacto.
- ✔ Total = suma de fases; primera y última fase según el tipo; handover según la regla o fijado; sin porcentaje.
- ✔ Enlaces disponibles (`--validar-enlaces`).
- ✔ Línea base, banco de preguntas y tipos consistentes (`check_baseline.py`), y referencia reproducida.
- Prerrequisitos, riesgos, exclusiones y supuestos no se contradicen.
- Ningún detalle permite replicar la implementación.
- Abrir el EML y comprobar `To`, `Subject`, las partes MIME y las 8 secciones.
