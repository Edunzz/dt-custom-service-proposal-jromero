"""Calcula horas por fase desde references/activity-baseline.json.

Uso:
  python -I estimate.py <seleccion.json>      estima una selección de actividades
  python -I estimate.py --ref                 reproduce el proyecto de referencia con cantidad_ref

seleccion.json:
{
  "actividades": {"F1.1": 4, "F3.3": 2, ...},   # id -> cantidad (por defecto la unidad de la actividad)
  "stages": 1,                                   # stages en alcance; >1 aplica factor a 'replicable-por-stage'
  "automatizacion": true,                        # define el factor por stage adicional
  "tenants": 1,                                  # >1 aplica tenant_adicional
  "factores": ["FA.legacy"],                     # ids de factores_ajuste justificados por el contexto
  "handover_h": null,                            # cifra fijada por el usuario (opcional)
  "proyecto_en_curso": false
}
"""
import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "references" / "activity-baseline.json"


def load():
    return json.loads(BASE.read_text(encoding="utf-8"))


def index(base):
    acts = {}
    for fase in base["fases"]:
        for tipo in fase["tipos_actividad"]:
            for a in tipo["actividades"]:
                acts[a["id"]] = (fase, tipo["tipo"], a)
    for a in base.get("actividades_proyecto_en_curso", []):
        acts[a["id"]] = ({"id": "PC", "nombre": "Aplicación de cambios", "orden": 0}, "configuracion", a)
    return acts


def round_half_up(x):
    return int(math.floor(x + 0.5))


def estimate(base, sel):
    acts = index(base)
    stages = sel.get("stages", 1)
    st = base["stages_ambiente"]["stage_adicional"]
    f_stage = st["factor_con_automatizacion"] if sel.get("automatizacion", True) else st["factor_sin_automatizacion"]
    factores = {f["id"]: f for f in base["factores_ajuste"]}
    fases, avisos = {}, []

    for aid, qty in sel["actividades"].items():
        if aid not in acts:
            raise SystemExit(f"Actividad desconocida: {aid}")
        fase, tipo, a = acts[aid]
        if a.get("horas_base") is None:
            continue
        h = a["horas_base"] * qty
        if stages > 1 and "replicable-por-stage" in a.get("consideraciones", []):
            h *= 1 + f_stage * (stages - 1)
        if a.get("calibracion") == "inicial" and h > 0:
            avisos.append(f"{aid} usa un valor inicial sin calibrar ({h:g} h)")
        if "fuera-de-alcance" in a.get("consideraciones", []):
            avisos.append(f"{aid} está fuera de alcance: declararlo en 'No incluido'")
        d = fases.setdefault(fase["id"], {"nombre": fase["nombre"], "orden": fase["orden"], "h": 0.0, "detalle": []})
        d["h"] += h
        d["detalle"].append((aid, a["nombre"], qty, round(h, 2)))

    for fid in sel.get("factores", []):
        f = factores[fid]
        for pid in f["aplica_a_fases"]:
            if pid in fases:
                if "factor" in f:
                    fases[pid]["h"] *= f["factor"]
                if "ajuste_h" in f:
                    fases[pid]["h"] += f["ajuste_h"]
    tenants = sel.get("tenants", 1)
    if tenants > 1:
        t = base["stages_ambiente"]["tenant_adicional"]
        for pid in t["aplica_a_fases"]:
            if pid in fases:
                fases[pid]["h"] *= 1 + t["factor"] * (tenants - 1)

    for d in fases.values():
        d["h"] = round_half_up(d["h"])

    if not sel.get("proyecto_en_curso", False):
        resto = sum(d["h"] for d in fases.values())
        r = base["reglas"]["handover"]
        calc = max(r["minimo_h"], math.floor(resto * r["porcentaje"] / 100))
        h = sel.get("handover_h") or calc
        fases["F9"] = {"nombre": "Documentación y handover", "orden": 99, "h": h,
                       "detalle": [("F9", f"regla: floor({r['porcentaje']} % × {resto}) = {calc}", 1, h)]}
    return dict(sorted(fases.items(), key=lambda kv: kv[1]["orden"])), avisos


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    base = load()
    if len(sys.argv) > 1 and sys.argv[1] == "--ref":
        sel = {"actividades": {}}
        for fid, (fase, _, a) in index(base).items():
            if a.get("cantidad_ref"):
                sel["actividades"][fid] = a["cantidad_ref"]
        ref = base["proyectos_referencia"][0]
        sel["handover_h"] = ref["fases_h"].get("F9")
    else:
        sel = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    fases, avisos = estimate(base, sel)
    total = 0
    for fid, d in fases.items():
        total += d["h"]
        print(f"{fid:4} {d['h']:>5}  {d['nombre']}")
        for aid, nombre, qty, h in d["detalle"]:
            print(f"        {aid:6} x{qty:<3} {h:>6g}  {nombre}")
    print(f"TOTAL {total}")
    for a in avisos:
        print("AVISO:", a)
    if len(sys.argv) > 1 and sys.argv[1] == "--ref":
        esperado = base["proyectos_referencia"][0]
        ok = all(fases[k]["h"] == v for k, v in esperado["fases_h"].items()) and total == esperado["total_h"]
        print("Reproduce", esperado["id"], "->", "OK" if ok else "DIFERENTE")
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
