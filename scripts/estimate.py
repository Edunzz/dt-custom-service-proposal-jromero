"""Calcula horas por fase desde references/activity-baseline.json.

Uso:
  python -I estimate.py <seleccion.json> [--json]   estima una selección de actividades
  python -I estimate.py --referencia                reproduce el proyecto de referencia con cantidad_ref

seleccion.json (solo "actividades" es obligatorio):
{
  "tipo_proyecto": ["implementacion-greenfield"],  # tipos de project-types.json; habilita la comparación
  "actividades": {"F1.1": 4, "F3.3": 2},           # id -> cantidad en la 'unidad' de la actividad
  "actividades_nuevas": [                          # actividades sin base: PERT ad hoc (calibración 'inicial')
    {"id": "N.1", "fase": "F3", "nombre": "...", "unidad": "aplicación", "cantidad": 1,
     "o": 2, "m": 4, "p": 8, "consideraciones": ["replicable-por-stage"]}
  ],
  "stages": 1,                                     # stages en alcance; >1 aplica el factor a 'replicable-por-stage'
  "automatizacion": true,                          # define el factor por stage adicional
  "tenants": 1,                                    # >1 aplica tenant_adicional
  "factores": ["FA.legacy"],                       # ids de factores_ajuste justificados por el contexto
  "fijar_fases": {"F3": 40},                       # horas fijadas por el consultor (se respetan tal cual)
  "handover_h": null,                              # handover fijado por el consultor (opcional)
  "proyecto_en_curso": false,                      # sin fase 1 ni handover (PC.1 por tarea)
  "sin_handover": false                            # capacitación pura o acompañamiento recurrente
}
"""
import json
import math
import sys
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "references"
BASE = REF / "activity-baseline.json"
TIPOS = REF / "project-types.json"


def load():
    return json.loads(BASE.read_text(encoding="utf-8"))


def load_tipos():
    if not TIPOS.exists():
        return {}
    return {t["id"]: t for t in json.loads(TIPOS.read_text(encoding="utf-8"))["tipos"]}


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


def pert(o, m, p):
    return round((o + 4 * m + p) / 6, 1)


def as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def estimate(base, sel):
    acts = index(base)
    fases_base = {f["id"]: f for f in base["fases"]}
    avisos = []

    for n in sel.get("actividades_nuevas", []):
        if n["id"] in acts:
            raise SystemExit(f"Actividad nueva con id existente: {n['id']}")
        if n["fase"] not in fases_base:
            raise SystemExit(f"Fase desconocida para {n['id']}: {n['fase']}")
        a = {"id": n["id"], "nombre": n["nombre"], "unidad": n.get("unidad", "proyecto"),
             "horas_base": pert(n["o"], n["m"], n["p"]), "calibracion": "inicial",
             "consideraciones": n.get("consideraciones", [])}
        acts[n["id"]] = (fases_base[n["fase"]], "nueva", a)
        sel.setdefault("actividades", {})[n["id"]] = n.get("cantidad", 1)
        avisos.append(f"{n['id']} es nueva: PERT ({n['o']} + 4×{n['m']} + {n['p']}) / 6 = {a['horas_base']:g} h por "
                      f"{a['unidad']}; agregarla al catálogo con calibración 'inicial' si se repite")

    stages = sel.get("stages", 1)
    st = base["stages_ambiente"]["stage_adicional"]
    f_stage = st["factor_con_automatizacion"] if sel.get("automatizacion", True) else st["factor_sin_automatizacion"]
    factores = {f["id"]: f for f in base["factores_ajuste"]}
    fases, horas_inicial, horas_actividades = {}, 0.0, 0.0

    for aid, qty in sel.get("actividades", {}).items():
        if aid not in acts:
            raise SystemExit(f"Actividad desconocida: {aid}")
        fase, tipo, a = acts[aid]
        if a.get("horas_base") is None:
            continue
        h = a["horas_base"] * qty
        if stages > 1 and "replicable-por-stage" in a.get("consideraciones", []):
            h *= 1 + f_stage * (stages - 1)
        horas_actividades += h
        if a.get("calibracion") == "inicial" and h > 0:
            horas_inicial += h
            avisos.append(f"{aid} usa un valor inicial sin calibrar ({h:g} h)")
        if "fuera-de-alcance" in a.get("consideraciones", []):
            avisos.append(f"{aid} está fuera de alcance: declararlo en 'No incluido'")
        d = fases.setdefault(fase["id"], {"nombre": fase["nombre"], "orden": fase["orden"], "h": 0.0, "detalle": []})
        d["h"] += h
        d["detalle"].append((aid, a["nombre"], qty, round(h, 2), a.get("calibracion", "")))

    for fid in sel.get("factores", []):
        if fid not in factores:
            raise SystemExit(f"Factor desconocido: {fid}")
        f = factores[fid]
        aplicado = False
        for pid in f["aplica_a_fases"]:
            if pid in fases:
                aplicado = True
                if "factor" in f:
                    fases[pid]["h"] *= f["factor"]
                if "ajuste_h" in f:
                    fases[pid]["h"] += f["ajuste_h"]
        if not aplicado:
            avisos.append(f"{fid} no se aplicó: ninguna de sus fases ({', '.join(f['aplica_a_fases'])}) está en la selección")
    tenants = sel.get("tenants", 1)
    if tenants > 1:
        t = base["stages_ambiente"]["tenant_adicional"]
        for pid in t["aplica_a_fases"]:
            if pid in fases:
                fases[pid]["h"] *= 1 + t["factor"] * (tenants - 1)

    for d in fases.values():
        d["h"] = round_half_up(d["h"])
    for pid, h in sel.get("fijar_fases", {}).items():
        if pid not in fases:
            raise SystemExit(f"fijar_fases: la fase {pid} no tiene actividades seleccionadas")
        fases[pid]["detalle"].append((pid, f"fijada por el consultor (cálculo: {fases[pid]['h']} h)", 1, h, "fijo"))
        fases[pid]["h"] = h

    sin_ho = sel.get("proyecto_en_curso", False) or sel.get("sin_handover", False)
    if sel.get("proyecto_en_curso", False) and "F1" in fases:
        avisos.append("Proyecto en curso con fase F1: quitarla salvo que el contexto la justifique")
    if not sin_ho:
        resto = sum(d["h"] for d in fases.values())
        r = base["reglas"]["handover"]
        calc = max(r["minimo_h"], math.floor(resto * r["porcentaje"] / 100))
        h = sel.get("handover_h") or calc
        fases["F9"] = {"nombre": "Documentación y handover", "orden": 99, "h": h,
                       "detalle": [("F9", f"regla: floor({r['porcentaje']} % × {resto}) = {calc}", 1, h, "regla")]}

    pct = 100 * horas_inicial / horas_actividades if horas_actividades else 0
    limite = base["reglas"].get("peso_inicial_max_pct", 30)
    if pct > limite:
        avisos.append(f"El {pct:.0f} % de las horas de actividades sale de valores 'inicial' (límite {limite} %): "
                      "revisar cantidades y avisarlo al consultor")
    meta = {"pct_inicial": round(pct, 1), "horas_inicial": round(horas_inicial, 1)}
    return dict(sorted(fases.items(), key=lambda kv: kv[1]["orden"])), avisos, meta


def compare(base, tipos_sel, fases, total):
    out = []
    for r in base.get("proyectos_referencia", []):
        if r.get("tipo_proyecto") not in tipos_sel:
            continue
        diff = (total - r["total_h"]) / r["total_h"] * 100
        por_fase = {k: (fases[k]["h"] if k in fases else 0, v) for k, v in r["fases_h"].items()}
        for k in fases:
            if k not in por_fase:
                por_fase[k] = (fases[k]["h"], 0)
        out.append({"id": r["id"], "tipo": r["tipo_proyecto"], "total_referencia": r["total_h"],
                    "diferencia_pct": round(diff, 1),
                    "por_fase": por_fase, "notas": r.get("tipo", "")})
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    base = load()
    if "--referencia" in flags:
        sel = {"actividades": {}}
        for fid, (fase, _, a) in index(base).items():
            if a.get("cantidad_ref"):
                sel["actividades"][fid] = a["cantidad_ref"]
        ref = base["proyectos_referencia"][0]
        sel["handover_h"] = ref["fases_h"].get("F9")
    elif args:
        sel = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    else:
        print(__doc__)
        sys.exit(2)

    tipos = load_tipos()
    tipos_sel = as_list(sel.get("tipo_proyecto"))
    for t in tipos_sel:
        if tipos and t not in tipos:
            raise SystemExit(f"Tipo de proyecto desconocido: {t}")
    fases, avisos, meta = estimate(base, sel)
    total = sum(d["h"] for d in fases.values())
    comp = compare(base, tipos_sel, fases, total)
    for c in comp:
        if c["tipo"] == tipos_sel[0] and abs(c["diferencia_pct"]) > 40:
            avisos.append(f"El total difiere {c['diferencia_pct']:+.0f} % de {c['id']} ({c['total_referencia']} h): revisar cantidades "
                          "o justificar la diferencia con el contexto")

    if "--json" in flags:
        print(json.dumps({
            "tipo_proyecto": tipos_sel,
            "fases": [{"id": k, "nombre": d["nombre"], "h": d["h"],
                       "detalle": [{"id": a, "nombre": n, "cantidad": q, "h": h, "calibracion": c}
                                   for a, n, q, h, c in d["detalle"]]} for k, d in fases.items()],
            "total": total, "pct_inicial": meta["pct_inicial"], "avisos": avisos, "comparacion": comp,
        }, ensure_ascii=False, indent=2))
    else:
        if tipos_sel:
            print("Tipo:", ", ".join(f"{t} ({tipos[t]['nombre']})" if t in tipos else t for t in tipos_sel))
        for fid, d in fases.items():
            print(f"{fid:4} {d['h']:>5}  {d['nombre']}")
            for aid, nombre, qty, h, _ in d["detalle"]:
                print(f"        {aid:6} x{qty:<3} {h:>6g}  {nombre}")
        print(f"TOTAL {total}")
        print(f"Peso de valores 'inicial': {meta['pct_inicial']:g} % de las horas de actividades")
        for c in comp:
            fases_txt = " | ".join(f"{k} {a}/{b}" for k, (a, b) in sorted(c["por_fase"].items()))
            print(f"Referencia {c['id']} ({c['total_referencia']} h): {c['diferencia_pct']:+g} %. "
                  f"Por fase (esta / referencia): {fases_txt}")
        for a in avisos:
            print("AVISO:", a)

    if "--referencia" in flags:
        esperado = base["proyectos_referencia"][0]
        ok = all(fases[k]["h"] == v for k, v in esperado["fases_h"].items()) and total == esperado["total_h"]
        print(f"Reproduce {esperado['id']}: {'CORRECTO' if ok else 'DIFERENTE'}")
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
