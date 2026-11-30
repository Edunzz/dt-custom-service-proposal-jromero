---
name: dt-custom-service-proposal-jromero
description: Estima esfuerzo, horas y entregables de servicios Dynatrace y genera la propuesta como EML con el formato Outlook de Jose Romero. Antes de estimar valida que el contexto tenga los datos mínimos; si faltan, responde solo con las preguntas mínimas y no genera nada, salvo que el usuario pida explícitamente proceder con supuestos. Las horas salen de una línea base JSON de actividades (fases, tipos, actividades, labels, stages y factores). Úsala para "estimación de servicios", "propuesta de servicios", "estimación de esfuerzo, horas y entregables", "cotizar horas" o "qué preguntas hacer para estimar".
version: 2.0.0
language: es
---

# dt-custom-service-proposal-jromero

## Objetivo
Estimar servicios Dynatrace con una línea base trazable y entregar un correo de propuesta breve, entendible para técnicos, negocio y ventas, sin exponer un procedimiento que un partner pueda replicar.

## Archivos
| Archivo | Uso |
|---|---|
| `references/activity-baseline.json` | Línea base: fases > tipos de actividad > actividades, con horas, labels, stages, factores, preguntas mínimas y proyectos de referencia. Única fuente de horas. |
| `references/estimation-method.md` | Cómo seleccionar actividades, aplicar factores, redondear y recalibrar. |
| `references/questions-format.md` | Validación de datos y formato de las preguntas mínimas. |
| `scripts/estimate.py` | Calcula horas por fase desde la línea base. `--ref` reproduce el proyecto de referencia. |
| `scripts/build_proposal_eml.py` | Genera el EML con el formato de referencia y valida horas, conteos y enlaces. |
| `assets/example-proposal.json` | Propuesta Gloria Centro: formato, partes y redacción esperadas. Copiarla como base. |

Ejecutar los scripts con `python -I` y rutas absolutas.

## Flujo obligatorio
1. **Extraer** del contexto: cliente e iniciativa, objetivo, aplicaciones y componentes con cantidades, versiones, stages, tenant, cuentas cloud, IdP, integraciones, entregables pedidos con cantidades, restricciones y aprobadores.
2. **Validar** completitud. Identificar las actividades del catálogo que aplican y revisar sus `datos_requeridos`. Si existe un contexto `dtctl` del cliente (`dtctl config get-contexts`, p. ej. `<cliente>_prod`), revisar el tenant en solo lectura con consultas acotadas y ventanas cortas, porque consumen DPS del cliente.
3. **Decidir:**
   - Faltan datos que cambian horas: responder **solo** con las preguntas mínimas (ver `references/questions-format.md`). No estimar ni generar el EML.
   - El usuario pidió **explícitamente** proceder con supuestos ("genera con supuestos", "asume lo que falte", "procede igual"): continuar y registrar cada supuesto en la sección 8.
   - Datos completos: continuar.
4. **Cotejar** versiones, prerrequisitos y límites en documentación oficial vigente (docs.dynatrace.com, Dynatrace Hub, repositorios oficiales). Verificar cada enlace. Lo que no se pueda validar va como prerrequisito o riesgo. No usar blogs, foros ni partners como respaldo principal.
5. **Estimar** con la línea base: crear el archivo de selección y ejecutar `scripts/estimate.py`. Si una actividad no existe en el catálogo, estimarla con PERT y agregarla al JSON con `"calibracion": "inicial"`.
6. **Redactar** la propuesta en un JSON con la forma de `assets/example-proposal.json`.
7. **Generar:** `python -I scripts/build_proposal_eml.py <propuesta.json> <salida.eml> --check-links`. Si hay errores, corregir y regenerar. Nombre del archivo: `propuesta-servicios-dynatrace-<slug>.eml`, en el directorio de trabajo.
8. **Responder** al usuario con la tabla `Fase | h`, el total, la ruta del EML y los hallazgos que cambiaron el riesgo. Avisar si actividades con calibración `inicial` pesan en el total.

## Estructura del correo (orden fijo)
- **Asunto:** `<Cliente> <Iniciativa>: Estimación de esfuerzo, horas y entregables`.
- **Saludo:** `Hola @Apellido, Nombre y @Apellido, Nombre:` con menciones a los destinatarios indicados. Sin destinatarios: `Hola,` y `To: destinatario@dynatrace.com`.
- **Intro:** `Comparto la propuesta de servicios técnicos Dynatrace para <Cliente>.`

1. **Resumen del contexto:** máximo 40 palabras. Qué tiene el cliente y qué necesita.
2. **Alcance:** máximo 45 palabras. Empieza con el total (`N h de Dynatrace Services para ...`) y enumera los entregables con cantidades.
3. **Prerrequisitos para iniciar:** viñetas breves, con enlace oficial cuando amerite.
4. **Plan, fases y estrategia:** tabla `Fase | Estrategia y actividades a alto nivel | Duración (h)` con fila Total y, debajo, la nota del esfuerzo del cliente.
5. **Entregables:** tabla `Entregable | Detalle | Valor aportado`.
6. **Riesgos y mitigación:** tabla `Riesgo | Impacto | Mitigación breve`.
7. **No incluido:** viñetas.
8. **Supuestos de estimación:** 2 o 3 viñetas.

- **Cierre:** `Regards,`. Sin firma; Outlook la agrega.
- El correo **no** lleva sección de preguntas.

## Redacción (tomada del correo de referencia)
- **Fases:** la primera es `1. Entendimiento, contextualización y diseño de arquitectura` y la última `N. Documentación y handover`. Los nombres largos se parten en dos líneas, porque la columna no se ajusta.
- **Actividades:** una línea por frente o componente (`AWS core: ...`, `Legacy core: ...`). Las enumeraciones de entregables van como sub-ítems `+`. Cerrar con `Incluye ...` (revisión, pruebas) después de una línea en blanco.
- **Cantidades explícitas:** `2 SLO base ... En total 4 SLO a implementar`, `plantillas (máx. 2)`, `1 workflow de ...`, `1 de AWS core y 1 de legacy core`.
- **Acotar el esfuerzo:** "Acompañamiento al equipo del cliente" (el cliente ejecuta), "Solo contempla una ronda de revisión del documento".
- **Handover:** "Consolidación de entregables y artefactos, sesiones de transferencia al equipo de <cliente>." Nunca mostrar el porcentaje.
- **Nota bajo la tabla de fases:** "Las horas son esfuerzo de Dynatrace Services. No incluyen el esfuerzo del cliente: ..." (instalaciones, stacks cloud, IdP, tagging, credenciales, ventanas de cambio).
- **Entregables:** el nombre lleva la cantidad (`4 SLO`, `6 dashboards`). Las listas van una por línea, con enlaces oficiales en el detalle y el valor en una frase.
- **Riesgos:** solo riesgos concretos del cliente: versiones con fecha y versión exacta, cobertura de extensiones, terceros, disponibilidad del cliente, open source o IA. Ningún riesgo sobre nuestro proceso (p. ej., "no tuvimos acceso al tenant").
- **No incluido:** topes (`Más de N SLO, N dashboards...`), extensiones custom (se derivan a partner), migraciones de SO o bases de datos, y tareas del cliente.
- **Supuestos:** tenant y stages en alcance; "servicio remoto con esfuerzo acotado ... una ronda de revisión por entregable".
- **Tono:** directo y neutro, sin marketing ni afirmaciones absolutas. Sin comandos, DQL, YAML, payloads ni pasos de configuración.

## Reglas de estimación
- Las horas salen de `references/activity-baseline.json`; no estimar de memoria.
- Horas enteras por fase; preferir números redondos.
- Handover: 7 % del resto redondeado hacia abajo, mínimo 2 h. Si el usuario fija otra cifra, usar `"handover_fijado_por_usuario": true`.
- Solo se cuenta el esfuerzo de Dynatrace Services; el del cliente va en la nota.
- Extensiones custom: 0 h, se derivan a partner y se registran como riesgo por falta de soporte oficial de marca.
- **Proyecto en curso:** sin fase 1 ni handover, la actividad `PC.1` por tarea y `"proyecto_en_curso": true`. No proponer reportes o diagnósticos ya entregados.
- Stages adicionales y un tenant por stage: aplicar `stages_ambiente`.
- Si el usuario envía una tabla de tareas con columnas de entregables u horas vacías, llenarla con las mismas horas del EML.

## Ajustes del usuario
- Si el usuario cambia horas, actualizar solo esas fases, recalcular el handover con la regla (salvo que lo fije), actualizar el total del alcance y regenerar.
- Al cerrar una propuesta, agregarla a `proyectos_referencia`. Si el ajuste fue sistemático (p. ej., dashboards siempre más bajos), recalibrar `horas_base` de esas actividades, marcarlas `calibrado` e informar qué cambió en la línea base.

## Control de calidad
El script valida los puntos marcados con ✔.
- ✔ Resumen ≤ 40 palabras, alcance ≤ 45 palabras y alcance con el total exacto.
- ✔ Total = suma de fases; primera y última fase obligatorias; handover según la regla o fijado; handover sin porcentaje.
- ✔ Enlaces disponibles (`--check-links`).
- Prerrequisitos, riesgos, exclusiones y supuestos no se contradicen.
- Ningún detalle permite replicar la implementación.
- Abrir el EML y comprobar `To`, `Subject`, las partes MIME y las 8 secciones.
