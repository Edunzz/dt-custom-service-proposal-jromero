# Estructura y redacción de la propuesta

`build_proposal_eml.py` arma el correo con este orden y valida lo marcado con ✔ en `SKILL.md`. La propuesta se escribe
en JSON con la forma de `assets/example-proposal.json`.

## Estructura (orden fijo)

| Parte | Español (`"idioma": "es"`) | Inglés (`"idioma": "en"`) |
|---|---|---|
| Asunto | `<Cliente> <Iniciativa>: Estimación de esfuerzo, horas y entregables` | `<Client> <Initiative>: Effort, hours and deliverables estimate` |
| Saludo | `Hola @Apellido, Nombre y @Apellido, Nombre:` (sin destinatarios: `Hola,`) | `Hi @Last, First and @Last, First,` (sin destinatarios: `Hi,`) |
| Intro | `Comparto la propuesta de servicios técnicos Dynatrace para <Cliente>.` | `Please find below the Dynatrace technical services proposal for <Client>.` |
| 1 | Resumen del contexto | Context summary |
| 2 | Alcance | Scope |
| 3 | Prerrequisitos para iniciar | Prerequisites |
| 4 | Plan, fases y estrategia | Plan, phases and strategy |
| 5 | Entregables | Deliverables |
| 6 | Riesgos y mitigación | Risks and mitigation |
| 7 | No incluido | Out of scope |
| 8 | Supuestos de estimación | Estimation assumptions |
| Cierre | `Regards,` | `Regards,` |

- El asunto usa `cliente` e `iniciativa` del JSON; `asunto` lo reemplaza completo.
- Sin destinatarios, el script usa `To: destinatario@dynatrace.com`.
- Sin firma: Outlook la agrega. El correo no lleva sección de preguntas.

## Contenido por sección
1. **Resumen del contexto:** máximo 40 palabras. Qué tiene el cliente y qué necesita.
2. **Alcance:** máximo 45 palabras. Empieza con el total (`N h de Dynatrace Services para ...` / `N h of Dynatrace
   Services to ...`) y enumera los entregables con cantidades.
3. **Prerrequisitos:** viñetas breves, con enlace oficial cuando amerite.
4. **Plan, fases y estrategia:** tabla `Fase | Estrategia y actividades a alto nivel | Duración (h)` con fila Total y,
   debajo, la nota del esfuerzo del cliente (`nota_fases`).
5. **Entregables:** tabla `Entregable | Detalle | Valor aportado`.
6. **Riesgos y mitigación:** tabla `Riesgo | Impacto | Mitigación breve`.
7. **No incluido:** viñetas.
8. **Supuestos de estimación:** 2 o 3 viñetas.

## Fases
- Primera fase: `1. Entendimiento, contextualización y diseño de arquitectura` (`1. Understanding, context gathering and
  architecture design`). Última: `N. Documentación y handover` (`N. Documentation and handover`).
- Proyecto en curso: sin esas dos fases. Capacitación pura o acompañamiento recurrente: sin handover
  (`"sin_handover": true`).
- Los nombres largos se parten en dos líneas (lista de dos strings), porque la columna no se ajusta.
- Las fases nuevas de la línea base se nombran así: `Assessment y optimización` (Assessment and optimization),
  `Migración de configuraciones y contenido` (Configuration and content migration), `Seguridad de aplicaciones`
  (Application security), `Acompañamiento recurrente` (Ongoing support), `Capacitación y habilitación` (Training and
  enablement). La numeración del correo es correlativa según las fases que entran.

## Redacción
- **Actividades:** una línea por frente o componente (`AWS core: ...`, `Legacy core: ...`). Las enumeraciones de
  entregables van como sub-ítems `+`. Cerrar con `Incluye ...` (revisión, pruebas) después de una línea en blanco.
- **Cantidades explícitas:** `2 SLO base ... En total 4 SLO a implementar`, `plantillas (máx. 2)`, `1 workflow de ...`,
  `1 de AWS core y 1 de legacy core`. El tope se repite en No incluido.
- **Acotar el esfuerzo:** "Acompañamiento al equipo del cliente" (el cliente ejecuta), "Solo contempla una ronda de
  revisión del documento".
- **Handover:** "Consolidación de entregables y artefactos, sesiones de transferencia al equipo de <cliente>." Nunca
  mostrar el porcentaje.
- **Nota bajo la tabla de fases:** "Las horas son esfuerzo de Dynatrace Services. No incluyen el esfuerzo del cliente:
  ..." (instalaciones, stacks cloud, IdP, tagging, credenciales, ventanas de cambio). En inglés: "Hours reflect Dynatrace
  Services effort only. They do not include the customer's effort: ...".
- **Entregables:** el nombre lleva la cantidad (`4 SLO`, `6 dashboards`). Las listas van una por línea, con enlaces
  oficiales en el detalle y el valor en una frase.
- **Riesgos:** solo riesgos concretos del cliente: versiones con fecha y versión exacta, cobertura de extensiones,
  terceros, disponibilidad del cliente, open source o IA. Ningún riesgo sobre nuestro proceso (p. ej., "no tuvimos
  acceso al tenant"). `catalog.py tipo <id>` sugiere riesgos típicos del tipo; usarlos solo si aplican.
- **No incluido:** topes (`Más de N SLO, N dashboards...`), extensiones custom (se derivan a partner), migraciones de SO
  o bases de datos, tareas del cliente y las exclusiones típicas del tipo que apliquen.
- **Supuestos:** tenant y stages en alcance; "servicio remoto con esfuerzo acotado ... una ronda de revisión por
  entregable"; cada factor aplicado y cada dato asumido.
- **Tono:** directo y neutro, sin marketing ni afirmaciones absolutas. Sin comandos, DQL, YAML, payloads ni pasos de
  configuración. Separadores " - ", " / " o " | ", nunca " · ".

## Por tipo de proyecto
| Tipo | Qué destacar |
|---|---|
| Migraciones | Inventario y paridad como entregables; doble corrida y apagado de la herramienta anterior en supuestos o No incluido. |
| Assessment | El entregable principal es el informe con hallazgos priorizados y hoja de ruta; la implementación de recomendaciones va en No incluido. |
| Capacitación | Audiencias, cantidad de sesiones y duración; certificaciones oficiales en No incluido. |
| Acompañamiento recurrente | Meses, horas por mes y cadencia; horas no usadas y soporte 24x7 en No incluido. |
| Seguridad | Licenciamiento de las capacidades en prerrequisitos; corrección de vulnerabilidades en No incluido. |
