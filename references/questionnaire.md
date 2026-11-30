# Cuestionario de entrevista

El cuestionario prepara la sesión de levantamiento con el cliente y, una vez respondido, es el punto de partida de la
estimación. Sale de `question-bank.json` filtrado por los tipos de `project-types.json`.

## Cuándo usarlo
- El usuario pide "el cuestionario para la entrevista", "qué le pregunto al cliente", "preguntas para el
  levantamiento" o "prepárame la sesión con <cliente>".
- El contexto es demasiado pobre para estimar y todavía no hubo entrevista: ofrecer el cuestionario en lugar de 8
  preguntas sueltas.

## Generarlo
1. Clasificar el pedido en 1 a 3 tipos (`catalog.py tipos`). El primero es el principal.
2. Pasar a `conocido` lo que el contexto ya responde, con el id de la pregunta (`catalog.py preguntas --tipo <id>`).
   Esas respuestas salen prellenadas y marcadas `(confirmar)`. Con `omitir_conocidas: true` no se repiten.
3. Escribir la entrada con la forma de `assets/example-questionnaire.json` en el directorio de trabajo y ejecutar:

```
python -I <skill>/scripts/questionnaire.py build cuestionario-entrada-<slug>.json cuestionario-<slug>.md
python -I <skill>/scripts/questionnaire.py build cuestionario-entrada-<slug>.json cuestionario-<slug>.md --eml cuestionario-<slug>.eml
```

| Campo | Uso |
|---|---|
| `tipos_proyecto` | Define los bloques y las preguntas clave (suben a prioridad 1). Vacío: cuestionario general. |
| `idioma` | `es` o `en`. Cambia preguntas, bloques y el correo. |
| `nivel` | `completo` (todo lo que aplica) o `esencial` (solo prioridad 1 y 2). |
| `conocido` | Respuestas que ya da el contexto. |
| `incluir` / `excluir` | Ids del banco para forzar o quitar preguntas. |
| `para` / `cc` | Destinatarios del `.eml`. |

## Qué contiene
- **`.md` para el consultor:** encabezado con cliente, tipos e idioma; bloques (contexto, estado actual, aplicaciones,
  ambientes, integraciones, datos, experiencia digital, seguridad, migración, acompañamiento, entregables y operación);
  cada pregunta con código (`C2`), prioridad (`P1` a `P4`), id, formato esperado, actividades que afecta y la línea
  `R:` para la respuesta. Al final, "Notas de la entrevista".
- **`.eml` para el cliente (opcional):** abre con "Lo que entendemos hasta ahora (por favor confirmar)", con lo que
  vino del contexto, y sigue con las preguntas pendientes por bloque, sin ids, prioridades ni actividades. Las P1 van
  marcadas con `*`. Es un borrador (`X-Unsent: 1`) para revisar en Outlook.

Prioridades: P1 cambia horas y sin ella no se estima; P2 cambia horas y, si falta, va como supuesto; P3 y P4 ayudan a
redactar la propuesta (riesgos, supuestos, prerrequisitos).

## Completarlo
- El consultor escribe en las líneas `R:` durante o después de la sesión. Si algo no aplica: "No aplica".
- Si el usuario entrega notas, un acta o la transcripción, Claude completa las líneas `R:` con lo que digan, sin
  inventar, y marca lo dudoso con `(confirmar)`. Lo que no encaja en ninguna pregunta va a "Notas de la entrevista".
- No mover los códigos ni los ids: `check` los usa para leer el archivo.

## Leerlo y pasar a la estimación

```
python -I <skill>/scripts/questionnaire.py check cuestionario-<slug>.md --json respuestas-<slug>.json
```

- Muestra respondidas, pendientes por prioridad y lo que sigue `(confirmar)`.
- **P1 pendientes:** imprime las preguntas mínimas (máximo 8) para responder al usuario. No estimar.
- **Sin P1 pendientes:** "LISTO PARA ESTIMAR". Seguir el modo 3 de `SKILL.md` con `respuestas-<slug>.json` como
  contexto: los tipos, las respuestas y las notas alimentan la selección de actividades y cantidades. Las P2 pendientes
  y las respuestas `(confirmar)` que pesan en horas van como supuestos.
