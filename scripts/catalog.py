"""Consulta la línea base, los tipos de proyecto y el banco de preguntas sin leer los JSON completos.

Uso:
  python -I catalog.py tipos                         lista los tipos de proyecto
  python -I catalog.py tipo <id> [--seleccion]       fases, actividades típicas, preguntas clave, riesgos y exclusiones;
                                                     --seleccion imprime un JSON de selección inicial para estimate.py
  python -I catalog.py fases                         lista las fases con su cantidad de actividades
  python -I catalog.py fase <F3>                     actividades de una fase
  python -I catalog.py actividad <F3.12>             detalle completo de una actividad
  python -I catalog.py buscar <texto>                busca en nombre, dominio, unidad y consideraciones
  python -I catalog.py preguntas [--tipo <id>] [--minimas]
  python -I catalog.py factores                      factores de ajuste y stages
  python -I catalog.py referencias                   proyectos de referencia
  python -I catalog.py resumen                       conteos por fase y calibración
"""
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "references"


def load(name):
    return json.loads((REF / name).read_text(encoding="utf-8"))


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def acts(base):
    for f in base["fases"]:
        for t in f["tipos_actividad"]:
            for a in t["actividades"]:
                yield f, t["tipo"], a
    for a in base.get("actividades_proyecto_en_curso", []):
        yield {"id": "PC", "nombre": "Aplicación de cambios (proyecto en curso)"}, "configuracion", a


def h(a):
    return "-" if a.get("horas_base") is None else f"{a['horas_base']:g} h"


def line(f, tipo, a):
    return (f"{a['id']:7} {h(a):>7} / {a['unidad']:<24} {a['calibracion']:<13} {a['nombre']}"
            + (f"  [{', '.join(a['consideraciones'])}]" if a.get("consideraciones") else ""))


def opt(flag):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else True
    return None


def matches(q, tipos):
    return q["aplica_a"] == "todos" or not tipos or any(t in q["aplica_a"] for t in tipos)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    cmd, arg = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None)
    base = load("activity-baseline.json")
    tipos = {t["id"]: t for t in load("project-types.json")["tipos"]}
    bank = load("question-bank.json")
    preguntas = {q["id"]: q for q in bank["preguntas"]}
    idx = {a["id"]: (f, t, a) for f, t, a in acts(base)}

    if cmd == "tipos":
        for t in tipos.values():
            refs = f"  referencia: {', '.join(t['referencias'])}" if t["referencias"] else ""
            print(f"{t['id']:30} {t['nombre']}. Fases: {' '.join(t['fases'])}{refs}")
            print(f"{'':30} Señales: {', '.join(t['senales'])}")
    elif cmd == "tipo":
        t = tipos.get(arg) or sys.exit(f"Tipo desconocido: {arg}. Ver: catalog.py tipos")
        if "--seleccion" in sys.argv:
            sel = {"tipo_proyecto": [t["id"]],
                   "actividades": {a: (idx[a][2].get("cantidad_ref") or 1) for a in t["actividades_tipicas"]},
                   "stages": 1, "automatizacion": True, "tenants": 1, "factores": [], "fijar_fases": {},
                   "handover_h": None, "proyecto_en_curso": t["opciones"].get("proyecto_en_curso", False),
                   "sin_handover": t["opciones"].get("sin_handover", False)}
            print(json.dumps(sel, ensure_ascii=False, indent=2))
            return
        print(f"{t['nombre']} ({t['id']}): {t['descripcion']}")
        if t["opciones"]:
            print("Opciones:", json.dumps(t["opciones"], ensure_ascii=False))
        print("Fases típicas:", " > ".join(t["fases"]))
        print("Actividades típicas (punto de partida; ajustar cantidades al contexto):")
        for a in t["actividades_tipicas"]:
            print("  " + line(*idx[a]))
        print("Preguntas clave:")
        for q in t["preguntas_clave"]:
            print(f"  {q:22} {preguntas[q]['pregunta']}")
        print("Riesgos típicos:", " | ".join(t["riesgos_tipicos"]))
        print("No incluido típico:", " | ".join(t["no_incluido_tipico"]))
        if t["referencias"]:
            print("Referencias:", ", ".join(t["referencias"]))
    elif cmd == "fases":
        for f in base["fases"]:
            n = sum(len(t["actividades"]) for t in f["tipos_actividad"])
            print(f"{f['id']:4} {n:>3} act.  {f['nombre']}  ->  {f.get('entregable_fase', '')}")
    elif cmd == "fase":
        f = next((x for x in base["fases"] if x["id"] == arg), None) or sys.exit(f"Fase desconocida: {arg}")
        print(f"{f['id']} {f['nombre']}" + (f". {f['notas']}" if f.get("notas") else ""))
        for t in f["tipos_actividad"]:
            print(f"  [{t['tipo']}]")
            for a in t["actividades"]:
                print("    " + line(f, t["tipo"], a))
    elif cmd == "actividad":
        f, t, a = idx.get(arg) or sys.exit(f"Actividad desconocida: {arg}")
        print(json.dumps({"fase": f"{f['id']} {f['nombre']}", "tipo": t, **a}, ensure_ascii=False, indent=2))
        for q in a.get("datos_requeridos", []):
            print(f"  {q}: {preguntas[q]['pregunta']}" if q in preguntas else f"  {q}: (no está en el banco)")
    elif cmd == "buscar":
        q = norm(" ".join(x for x in sys.argv[2:] if not x.startswith("--")))
        for f, t, a in acts(base):
            texto = norm(" ".join([a["nombre"], a["unidad"], *a.get("dominio", []), *a.get("consideraciones", [])]))
            if q in texto:
                print(f"{f['id']:4} " + line(f, t, a))
    elif cmd == "preguntas":
        tsel = opt("--tipo")
        tsel = [tsel] if isinstance(tsel, str) else []
        clave = {c for t in tsel for c in tipos[t]["preguntas_clave"]}
        bloques = {b["id"]: b["nombre"] for b in bank["bloques"]}
        for qq in bank["preguntas"]:
            if not matches(qq, tsel):
                continue
            p = 1 if qq["id"] in clave else qq["prioridad"]
            if "--minimas" in sys.argv and not (qq["minima"] or qq["id"] in clave):
                continue
            print(f"P{p} {qq['id']:22} {bloques[qq['bloque']]:<36} {qq['pregunta']}")
    elif cmd == "factores":
        for f in base["factores_ajuste"]:
            ef = f"×{f['factor']}" if "factor" in f else f"+{f['ajuste_h']} h"
            print(f"{f['id']:16} {ef:>7} en {', '.join(f['aplica_a_fases']):12} {f['condicion']}")
        st = base["stages_ambiente"]
        print(f"Stage adicional: +{st['stage_adicional']['factor_con_automatizacion']:.0%} con automatización, "
              f"+{st['stage_adicional']['factor_sin_automatizacion']:.0%} sin ella (actividades replicable-por-stage)")
        print(f"Tenant adicional: +{st['tenant_adicional']['factor']:.0%} en {', '.join(st['tenant_adicional']['aplica_a_fases'])}")
    elif cmd == "referencias":
        for r in base["proyectos_referencia"]:
            fases = " ".join(f"{k}:{v:g}" for k, v in r["fases_h"].items())
            print(f"{r['id']:28} {r.get('tipo_proyecto', '-'):26} {r['total_h']:>6g} h  {fases}")
            print(f"{'':28} {r['tipo']}")
    elif cmd == "resumen":
        c, por_fase = Counter(), Counter()
        for f, t, a in acts(base):
            c[a["calibracion"]] += 1
            por_fase[f["id"]] += 1
        print("Actividades:", sum(c.values()), dict(c))
        print("Por fase:", dict(por_fase))
        print("Tipos de proyecto:", len(tipos), "| Preguntas:", len(bank["preguntas"]),
              "| Referencias:", len(base["proyectos_referencia"]), "| Línea base", base["version"], base["actualizado"])
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
