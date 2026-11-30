# Validación de datos y preguntas mínimas

## Cuándo preguntar
Antes de estimar, revisar los `datos_requeridos` de cada actividad seleccionada (`catalog.py actividad <id>`).
- Si falta un dato que **cambia horas**, responder solo con las preguntas y detenerse: sin estimación y sin EML.
- Generar con supuestos solo si el usuario lo pide explícitamente. En ese caso, cada dato faltante se convierte en un
  supuesto de la sección 8.
- Si el usuario pide "las preguntas" o "el formato de preguntas", devolver solo el listado mínimo.
- Si todavía no hubo entrevista y faltan muchos datos, ofrecer el cuestionario completo (`references/questionnaire.md`).
- Si ya hay un cuestionario respondido, `questionnaire.py check` arma este listado con las P1 pendientes.

## Qué preguntar
- Solo los datos ausentes, tomados de `question-bank.json` (`catalog.py preguntas --tipo <id> --minimas`), en orden de
  prioridad. Las preguntas clave del tipo de proyecto tienen prioridad 1.
- Máximo 8 preguntas, una línea cada una, sin explicación.
- No repetir lo que el contexto ya responde.
- No preguntar detalles de ejecución: definición de uptime, calendario de mantenimiento, mapeo de tags o host groups,
  formato de reportes, reglas de conteo de pods. Eso se resuelve en la ejecución.
- No preguntar lo que se puede verificar en la documentación oficial (por ejemplo, si existe una extensión oficial) o en
  el tenant con `dtctl`.
- En inglés, usar el texto `en` del banco.

## Formato
```
Para estimar necesito confirmar:
1. ¿Cuántas aplicaciones se implementan en este servicio y de qué tipo?
2. Por aplicación, ¿qué componentes y cuántos (hosts, funciones, clústeres, bases de datos, SAP)?
3. ¿Qué stages entran en el alcance (dev, qa, prd)?
4. ¿Cuántos dashboards, SLO, notebooks y workflows esperan?
```

Si el usuario pide las preguntas para enviarlas al cliente, se usa el mismo listado con el saludo y el cierre del
correo (`Hola ...:` / `Regards,`). Se genera un EML solo si lo pide; para un cuestionario completo por correo, usar
`questionnaire.py build ... --eml`.
