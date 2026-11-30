# Método de estimación

La única fuente de horas es `activity-baseline.json`. Este documento explica cómo usarla.

## Estructura de la línea base
- `fases[]` > `tipos_actividad[]` > `actividades[]`. Cada actividad tiene `horas_base` por `unidad`, `cantidad_ref` (cantidad del proyecto de referencia), `dominio`, `consideraciones`, `calibracion` y `datos_requeridos`.
- `labels`: vocabulario para clasificar (`tipo_actividad`, `dominio`, `consideracion`, `calibracion`, `entregable`).
- `stages_ambiente`: el factor por stage adicional (dev/qa/prd) se aplica a las actividades con `replicable-por-stage`. `tenant_adicional` se aplica cuando hay un tenant por stage.
- `factores_ajuste`: multiplicadores o horas adicionales por fase. Solo se aplican si el contexto los justifica.
- `preguntas_minimas`: la pregunta que se hace cuando falta un dato requerido.
- `proyectos_referencia`: propuestas cerradas que sirven para comparar.

Los ratios del método anterior (dashboard de negocio 12 h, preparación de datos de negocio 12 h, workflow con integraciones 12 h, extensión oficial 4 h, alerta 2 h × factor) siguen en el catálogo con `calibracion: "metodo-previo"`. El dashboard técnico de 4 h se reemplazó por los valores calibrados de 1,5 y 2,5 h, que parten de plantillas y datos validados. Para dashboards desde cero se aplica `FA.cero`.

## Pasos
1. Clasificar el pedido por dominio y tipo de actividad.
2. Elegir las actividades de cada fase y su cantidad según la `unidad` (aplicación, dashboard, cuenta cloud...).
3. Escribir la selección y calcular:

```json
{
  "actividades": {"F1.1": 4, "F1.2": 1, "F3.3": 2, "F6.2": 4},
  "stages": 1,
  "automatizacion": true,
  "tenants": 1,
  "factores": [],
  "handover_h": null,
  "proyecto_en_curso": false
}
```

`python -I scripts/estimate.py <seleccion.json>` imprime las horas por fase, el detalle por actividad, el total y los avisos (valores `inicial` o fuera de alcance).

4. Comparar el total con `proyectos_referencia` de un tipo similar. Si difiere mucho sin una razón del contexto, revisar las cantidades.
5. Llevar las horas por fase al JSON de la propuesta (`fases[].horas`).

## Reglas
- Cada fase se redondea a horas enteras; se prefieren números redondos.
- Handover: `floor(7 % × resto)`, mínimo 2 h. El usuario puede fijar otra cifra.
- Si una actividad no tiene base, usar `PERT = (O + 4M + P) / 6`, agregarla al catálogo con `calibracion: "inicial"` y avisarle al usuario.
- Factores de incertidumbre que justifican un ajuste: múltiples ambientes, datos no validados, conectores no oficiales, dependencias de red o terceros, versiones no confirmadas, aceptación ambigua, volumen o cardinalidad desconocidos y ventanas de cambio.
- Extensión custom: 0 h de Dynatrace Services. Se deriva a partner y se registra como riesgo.

## Recalibración
Cuando el usuario corrige horas y da por cerrada la propuesta:
1. Agregar el proyecto a `proyectos_referencia` con las horas finales por fase.
2. Si la corrección fue sistemática, ajustar las `horas_base` de las actividades involucradas para que `estimate.py` reproduzca las horas finales con las cantidades de esa propuesta, y marcarlas `calibrado`.
3. Actualizar `actualizado` y `version` del JSON y validar con `scripts/estimate.py --ref`.
