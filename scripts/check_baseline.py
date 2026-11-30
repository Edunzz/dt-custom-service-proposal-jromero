"""Valida la integridad de la línea base, el banco de preguntas y los tipos de proyecto.

Uso:
  python -I check_baseline.py

Revisa ids únicos, labels definidos, PERT consistente con horas_base, preguntas y actividades referenciadas,
tipos de proyecto y proyectos de referencia, y reproduce el proyecto de referencia con estimate.py.
Termina con código 1 si hay errores. Correrlo después de cada recalibración o alta de actividades.
"""
import fnmatch
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "references"


def load(name):
    return json.loads((REF / name).read_text(encoding="utf-8"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    base, bank, tipos = load("activity-baseline.json"), load("question-bank.json"), load("project-types.json")
    errors, warnings = [], []
    lb = base["labels"]
    fases = {f["id"]: f for f in base["fases"]}
    acts = {}
    for f in base["fases"]:
        for t in f["tipos_actividad"]:
            if t["tipo"] not in lb["tipo_actividad"] and t["tipo"] != "nueva":
                errors.append(f"{f['id']}: tipo de actividad sin label: {t['tipo']}")
            for a in t["actividades"]:
                if a["id"] in acts:
                    errors.append(f"Id duplicado: {a['id']}")
                acts[a["id"]] = a
                if not a["id"].startswith(f["id"] + "."):
                    errors.append(f"{a['id']} está en la fase {f['id']}")
    for a in base.get("actividades_proyecto_en_curso", []):
        acts[a["id"]] = a

    preguntas = {q["id"]: q for q in bank["preguntas"]}
    if len(preguntas) != len(bank["preguntas"]):
        errors.append("Banco de preguntas con ids duplicados")
    sin_pert = []
    for a in acts.values():
        for k in ("id", "nombre", "dominio", "consideraciones", "unidad", "horas_base", "calibracion"):
            if k not in a:
                errors.append(f"{a['id']}: falta '{k}'")
        if a.get("calibracion") not in lb["calibracion"]:
            errors.append(f"{a['id']}: calibración sin label: {a.get('calibracion')}")
        for d in a.get("dominio", []):
            if d not in lb["dominio"]:
                errors.append(f"{a['id']}: dominio sin label: {d}")
        for c in a.get("consideraciones", []):
            if c not in lb["consideracion"]:
                errors.append(f"{a['id']}: consideración sin label: {c}")
        for q in a.get("datos_requeridos", []):
            if q not in preguntas:
                errors.append(f"{a['id']}: dato requerido sin pregunta en el banco: {q}")
        if "pert" in a:
            p = a["pert"]
            calc = round((p["o"] + 4 * p["m"] + p["p"]) / 6, 1)
            if abs(calc - a["horas_base"]) > 0.05:
                errors.append(f"{a['id']}: horas_base {a['horas_base']} no coincide con PERT {calc}")
            if not p["o"] <= p["m"] <= p["p"]:
                errors.append(f"{a['id']}: PERT sin orden o <= m <= p")
        elif a.get("calibracion") == "inicial" and a.get("horas_base"):
            sin_pert.append(a["id"])

    if sin_pert:
        warnings.append(f"{len(sin_pert)} valores 'inicial' anteriores a la 2.0 sin PERT registrado "
                        f"(conviene registrarlo al recalibrar): {', '.join(sin_pert)}")
    factores = {f["id"] for f in base["factores_ajuste"]}
    for f in base["factores_ajuste"]:
        for pid in f["aplica_a_fases"]:
            if pid not in fases:
                errors.append(f"{f['id']}: fase desconocida {pid}")
    especiales = {"tipo_proyecto", "propuesta", "stages_ambiente", "stages_ambiente.tenant_adicional"}
    bloques = {b["id"] for b in bank["bloques"]}
    tipo_ids = {t["id"] for t in tipos["tipos"]}
    for q in bank["preguntas"]:
        if q["bloque"] not in bloques:
            errors.append(f"{q['id']}: bloque desconocido {q['bloque']}")
        if q["formato"] not in bank["formatos"]:
            errors.append(f"{q['id']}: formato desconocido {q['formato']}")
        if not q.get("es") or not q.get("en"):
            errors.append(f"{q['id']}: falta el texto en español o inglés")
        if q["aplica_a"] != "todos":
            for t in q["aplica_a"]:
                if t not in tipo_ids:
                    errors.append(f"{q['id']}: tipo de proyecto desconocido {t}")
        for x in q["afecta"]:
            ok = (x in acts or x in factores or x in especiales or x in lb["consideracion"]
                  or ("*" in x and fnmatch.filter(acts, x)))
            if not ok:
                errors.append(f"{q['id']}: 'afecta' sin destino: {x}")
    for t in tipos["tipos"]:
        for pid in t["fases"]:
            if pid not in fases and pid != "PC":
                errors.append(f"{t['id']}: fase desconocida {pid}")
        for a in t["actividades_tipicas"]:
            if a not in acts:
                errors.append(f"{t['id']}: actividad desconocida {a}")
            elif a.split(".")[0] not in t["fases"] and not a.startswith("PC"):
                warnings.append(f"{t['id']}: {a} está fuera de sus fases típicas")
        for q in t["preguntas_clave"]:
            if q not in preguntas:
                errors.append(f"{t['id']}: pregunta clave desconocida {q}")
        for b in t["bloques"]:
            if b not in bloques:
                errors.append(f"{t['id']}: bloque desconocido {b}")
        refs = {r["id"] for r in base["proyectos_referencia"]}
        for r in t["referencias"]:
            if r not in refs:
                errors.append(f"{t['id']}: referencia desconocida {r}")
    for r in base["proyectos_referencia"]:
        if r.get("tipo_proyecto") not in tipo_ids:
            errors.append(f"{r['id']}: tipo de proyecto desconocido {r.get('tipo_proyecto')}")
        for k in r["fases_h"]:
            if k not in fases and k != "PC":
                errors.append(f"{r['id']}: fase desconocida {k}")
        if abs(sum(r["fases_h"].values()) - r["total_h"]) > 0.01:
            errors.append(f"{r['id']}: la suma de fases no da total_h")

    spec = importlib.util.spec_from_file_location("estimate", Path(__file__).resolve().parent / "estimate.py")
    est = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(est)
    ref = base["proyectos_referencia"][0]
    sel = {"actividades": {aid: a["cantidad_ref"] for aid, a in acts.items() if a.get("cantidad_ref")},
           "handover_h": ref["fases_h"].get("F9")}
    fases_est, _, _ = est.estimate(base, sel)
    total = sum(d["h"] for d in fases_est.values())
    if total != ref["total_h"] or any(fases_est.get(k, {}).get("h") != v for k, v in ref["fases_h"].items()):
        errors.append(f"La línea base no reproduce {ref['id']} ({total} h frente a {ref['total_h']} h)")

    cal = {}
    for a in acts.values():
        cal[a["calibracion"]] = cal.get(a["calibracion"], 0) + 1
    print(f"Línea base {base['version']} ({base['actualizado']}): {len(acts)} actividades {cal}, {len(fases)} fases, "
          f"{len(factores)} factores | {len(preguntas)} preguntas | {len(tipo_ids)} tipos de proyecto | "
          f"{len(base['proyectos_referencia'])} referencias | reproduce {ref['id']}: {total} h")
    for w in warnings:
        print("AVISO:", w)
    for e in errors:
        print("ERROR:", e)
    print("OK" if not errors else f"{len(errors)} errores")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
