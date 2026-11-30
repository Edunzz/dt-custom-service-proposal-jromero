# Método de estimación

La única fuente de horas es `activity-baseline.json`. Este documento explica cómo usarla. Para consultarla sin leer el
JSON completo, usar `scripts/catalog.py`.

## Estructura de la línea base
- `fases[]` > `tipos_actividad[]` > `actividades[]`. Cada actividad tiene `horas_base` por `unidad`, `cantidad_ref`
  (cantidad del proyecto de referencia), `dominio`, `consideraciones`, `calibracion`, `datos_requeridos` y, si salió de
  un PERT, `pert: {o, m, p}`.
- Fases: F1 Entendimiento, F11 Assessment y optimización, F2 Configuración inicial del tenant, F3 Implementación,
  F10 Migración de configuraciones y contenido, F4 Automatización, F5 SLO, F6 Dashboards, F7 RCA, F8 Workflows,
  F12 Seguridad de aplicaciones, F14 Acompañamiento recurrente, F13 Capacitación y F9 Documentación y handover.
- `labels`: vocabulario para clasificar (`tipo_actividad`, `dominio`, `consideracion`, `calibracion`, `entregable`).
- `stages_ambiente`: el factor por stage adicional (dev/qa/prd) se aplica a las actividades con `replicable-por-stage`.
  `tenant_adicional` se aplica cuando hay un tenant por stage.
- `factores_ajuste`: multiplicadores o horas adicionales por fase. Solo se aplican si el contexto los justifica.
- `proyectos_referencia`: propuestas cerradas con su `tipo_proyecto`, que sirven para comparar.
- Las preguntas están en `question-bank.json` y los tipos de proyecto en `project-types.json`.

Calibración:

| Estado | Significado |
|---|---|
| `calibrado` | Validado por el consultor en una propuesta real. |
| `metodo-previo` | Ratio del método anterior (dashboard de negocio 12 h, datos de negocio 12 h, workflow con integraciones 12 h, extensión oficial 4 h, alerta 2 h × factor); vigente hasta recalibrar. |
| `inicial` | Valor de partida (PERT) sin validar. `estimate.py` avisa cuando pesa más del 30 % del total. |
| `fijo` | Horas acordadas con el cliente (bolsa de horas). |

El dashboard técnico de 4 h se reemplazó por los valores calibrados de 1,5 y 2,5 h, que parten de plantillas y datos
validados. Para dashboards desde cero se aplica `FA.cero`.

## Pasos
1. Clasificar el pedido en 1 a 3 tipos de proyecto (`catalog.py tipos`). El primero es el principal.
2. Generar la selección inicial del tipo principal: `catalog.py tipo <id> --seleccion > seleccion-<slug>.json`.
3. Ajustar la selección al contexto:
   - Cantidades según la `unidad` de cada actividad (aplicación, dashboard, oleada, bloque de 10 reglas...).
   - Agregar actividades de los tipos complementarios o del catálogo (`catalog.py tipo <otro>`, `catalog.py fase F3`,
     `catalog.py buscar kubernetes`) y quitar las que no aplican.
   - `stages`, `automatizacion`, `tenants` y `factores` según el contexto (`catalog.py factores`).
   - Actividad sin base en el catálogo: `actividades_nuevas` con `o`, `m` y `p` (PERT) y su fase.
   - Horas fijadas por el consultor: `fijar_fases` y, para el handover, `handover_h`.
4. Calcular: `python -I scripts/estimate.py seleccion-<slug>.json` (o `--json` para leer el resultado). Imprime horas por
   fase, detalle por actividad, total, peso de valores `inicial`, comparación con los proyectos de referencia de los
   tipos elegidos y avisos.
5. Revisar los avisos:
   - Peso de valores `inicial` mayor al 30 %: revisar cantidades y avisarlo al consultor en la respuesta.
   - Diferencia mayor al 40 % con la referencia del tipo principal: revisar cantidades o justificar la diferencia con el
     contexto (más aplicaciones, más stages, otro alcance).
6. Llevar las horas por fase al JSON de la propuesta (`fases[].horas`), con la numeración correlativa del correo.

Ejemplo de selección: `assets/example-selection.json`.

## Reglas
- Cada fase se redondea a horas enteras; se prefieren números redondos.
- Handover: `floor(7 % × resto)`, mínimo 2 h. El usuario puede fijar otra cifra.
- Proyecto en curso: `"proyecto_en_curso": true`, sin F1 ni F9, `PC.1` por tarea.
- Capacitación pura o acompañamiento recurrente: `"sin_handover": true`.
- Si una actividad no tiene base, usar `PERT = (O + 4M + P) / 6` en `actividades_nuevas`. Si se repite en otra
  propuesta, agregarla al catálogo con `calibracion: "inicial"`, `pert` y `datos_requeridos`, y avisarle al usuario.
- Factores de incertidumbre que justifican un ajuste: múltiples ambientes, datos no validados, conectores no oficiales,
  dependencias de red o terceros, versiones no confirmadas, aceptación ambigua, volumen o cardinalidad desconocidos y
  ventanas de cambio.
- Extensión custom: 0 h de Dynatrace Services. Se deriva a partner y se registra como riesgo.

## Recalibración
Cuando el usuario corrige horas y da por cerrada la propuesta:
1. Agregar el proyecto a `proyectos_referencia` con `tipo_proyecto` y las horas finales por fase.
2. Si la corrección fue sistemática, ajustar las `horas_base` de las actividades involucradas para que `estimate.py`
   reproduzca las horas finales con las cantidades de esa propuesta, y marcarlas `calibrado`. Con un solo dato que no
   permite repartir la baja entre actividades, registrar la nota y no recalibrar.
3. Actualizar `actualizado` y `version` del JSON y validar con `scripts/check_baseline.py` (incluye la reproducción del proyecto de referencia).
