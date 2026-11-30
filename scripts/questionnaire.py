"""Cuestionario de entrevista: lo genera según el tipo de proyecto y lo lee una vez respondido.

Uso:
  python -I questionnaire.py build <entrada.json> <salida.md> [--eml <salida.eml>]
  python -I questionnaire.py check <cuestionario.md> [--json <salida.json>]

entrada.json (ver assets/example-questionnaire.json):
{
  "cliente": "Gloria", "iniciativa": "Centro de monitoreo",
  "tipos_proyecto": ["implementacion-greenfield"],   # de project-types.json; vacío = cuestionario general
  "idioma": "es",                                    # es | en
  "nivel": "completo",                               # completo | esencial (solo prioridad 1 y 2)
  "conocido": {"q.stages": "Solo prd"},              # respuestas que ya da el contexto (quedan para confirmar)
  "omitir_conocidas": false,                         # true: no repite lo que ya se sabe
  "incluir": [], "excluir": [],                      # ids del banco para forzar o quitar
  "para": [{"nombre": "Apellido, Nombre", "email": "..."}], "cc": []   # solo para --eml
}

build: el .md es para el consultor (prioridad, id y actividades que afecta) y se completa en la línea "R:".
       --eml genera además un borrador para enviar las preguntas al cliente, sin datos internos.
check: cuenta respuestas, lista pendientes por prioridad, arma las preguntas mínimas (máximo 8) y dice si
       ya se puede estimar. --json guarda las respuestas como punto de partida de la estimación.
"""
import datetime
import html
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "references"
PENDIENTE = {"", "-", "?", "pendiente", "tbd", "por definir", "pending"}
CONFIRMAR = ("(confirmar)", "(to confirm)")
L = {
    "es": {"titulo": "Cuestionario de levantamiento", "tipo": "Tipo de servicio", "general": "General",
           "resumen": "Preguntas: {n} (P1: {p1}, P2: {p2}, P3 o más: {p3}). Respuestas previas del contexto: {k}.",
           "uso": "Cómo usarlo: anota cada respuesta en la línea \"R:\". P1 y P2 cambian horas; sin las P1 no se "
                  "estima. Si algo no aplica, escribe \"No aplica\". Lo que vino del contexto está marcado "
                  "(confirmar).",
           "formato": "Formato", "afecta": "Afecta", "notas": "Notas de la entrevista",
           "subject": "{titulo}: Preguntas para la sesión de levantamiento",
           "intro": "Para preparar la estimación de servicios de {titulo}, comparto las preguntas que revisaremos en "
                    "la sesión de levantamiento. Si pueden adelantar algunas respuestas, llegaremos con una "
                    "propuesta más precisa.",
           "clave": "Las preguntas marcadas con * son las que más influyen en la estimación.",
           "entendemos": "Lo que entendemos hasta ahora (por favor confirmar)",
           "minimas": "Para estimar necesito confirmar:"},
    "en": {"titulo": "Discovery questionnaire", "tipo": "Service type", "general": "General",
           "resumen": "Questions: {n} (P1: {p1}, P2: {p2}, P3 or lower: {p3}). Answers taken from context: {k}.",
           "uso": "How to use it: write each answer on the \"R:\" line. P1 and P2 change hours; without the P1 "
                  "answers there is no estimate. If something does not apply, write \"N/A\". Answers taken from the "
                  "context are marked (to confirm).",
           "formato": "Format", "afecta": "Affects", "notas": "Interview notes",
           "subject": "{titulo}: Questions for the discovery session",
           "intro": "To prepare the services estimate for {titulo}, please find below the questions we will go "
                    "through in the discovery session. Answering some of them in advance will help us bring a more "
                    "accurate proposal.",
           "clave": "Questions marked with * have the largest impact on the estimate.",
           "entendemos": "What we understand so far (please confirm)",
           "minimas": "To estimate, I need to confirm:"},
}
Q_LINE = re.compile(r"^\*\*([A-Z]{1,2}\d+)\.\s+(.*?)\*\*\s+`P(\d)`\s+`(q\.[a-z_]+)`")


def load(name):
    return json.loads((REF / name).read_text(encoding="utf-8"))


def bpe():
    spec = importlib.util.spec_from_file_location("bpe", Path(__file__).resolve().parent / "build_proposal_eml.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def letters(i):
    return chr(ord("A") + i) if i < 26 else "A" + chr(ord("A") + i - 26)


def select(cfg, bank, tipos_all):
    tipos = cfg.get("tipos_proyecto", []) or []
    for t in tipos:
        if t not in tipos_all:
            raise SystemExit(f"Tipo de proyecto desconocido: {t}. Ver: catalog.py tipos")
    clave = {q for t in tipos for q in tipos_all[t]["preguntas_clave"]}
    bloques_ok = {b for t in tipos for b in tipos_all[t]["bloques"]} or {b["id"] for b in bank["bloques"]}
    incluir, excluir = set(cfg.get("incluir", [])), set(cfg.get("excluir", []))
    conocido = dict(cfg.get("conocido", {}))
    if tipos and "q.tipo_proyecto" not in conocido:
        clave_nombre = "nombre_en" if cfg.get("idioma", "es") == "en" else "nombre"
        conocido["q.tipo_proyecto"] = " / ".join(tipos_all[t][clave_nombre] for t in tipos)
    ids = {q["id"] for q in bank["preguntas"]}
    for x in list(incluir) + list(excluir) + list(conocido):
        if x not in ids:
            raise SystemExit(f"Pregunta desconocida: {x}. Ver: catalog.py preguntas")
    nivel = cfg.get("nivel", "completo")
    out = []
    for pos, q in enumerate(bank["preguntas"]):
        explicito = q["aplica_a"] != "todos" and any(t in q["aplica_a"] for t in tipos)
        aplica = q["aplica_a"] == "todos" or explicito or not tipos
        ok = (q["id"] in incluir or q["id"] in clave or q["id"] in conocido
              or (aplica and (q["bloque"] in bloques_ok or explicito)))
        if not ok or q["id"] in excluir:
            continue
        if cfg.get("omitir_conocidas") and q["id"] in conocido:
            continue
        p = 1 if q["id"] in clave else q["prioridad"]
        if nivel == "esencial" and p > 2 and q["id"] not in incluir and q["id"] not in conocido:
            continue
        out.append({**q, "p": p, "pos": pos, "conocido": conocido.get(q["id"], "")})
    orden = [b["id"] for b in bank["bloques"]]
    out.sort(key=lambda q: (orden.index(q["bloque"]), q["p"], q["pos"]))
    return out, tipos


def group(qs, bank, idioma):
    nombres = {b["id"]: b[idioma] for b in bank["bloques"]}
    grupos = []
    for q in qs:
        if not grupos or grupos[-1]["id"] != q["bloque"]:
            grupos.append({"id": q["bloque"], "nombre": nombres[q["bloque"]], "qs": []})
        grupos[-1]["qs"].append(q)
    for i, g in enumerate(grupos):
        g["letra"] = letters(i)
        for j, q in enumerate(g["qs"], 1):
            q["codigo"] = f"{g['letra']}{j}"
    return grupos


def build(cfg_path, out_md, out_eml=None):
    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    idioma = cfg.get("idioma", "es")
    if idioma not in L:
        raise SystemExit("idioma no soportado (usar es o en)")
    tx = L[idioma]
    bank, tipos_all = load("question-bank.json"), {t["id"]: t for t in load("project-types.json")["tipos"]}
    qs, tipos = select(cfg, bank, tipos_all)
    grupos = group(qs, bank, idioma)
    fmt = bank["formatos"]
    titulo = cfg["cliente"] + (" " + cfg["iniciativa"] if cfg.get("iniciativa") else "")
    conf = CONFIRMAR[0] if idioma == "es" else CONFIRMAR[1]
    nombre_tipo = lambda t: tipos_all[t]["nombre"] if idioma == "es" else tipos_all[t]["nombre_en"]

    md = ["---", f"cliente: {cfg['cliente']}", f"iniciativa: {cfg.get('iniciativa', '')}",
          f"tipos_proyecto: {', '.join(tipos)}", f"idioma: {idioma}", f"nivel: {cfg.get('nivel', 'completo')}",
          f"generado: {datetime.date.today().isoformat()}", "---", "", f"# {tx['titulo']}: {titulo}", "",
          f"{tx['tipo']}: {' / '.join(nombre_tipo(t) for t in tipos) or tx['general']}", "",
          tx["resumen"].format(n=len(qs), p1=sum(q["p"] == 1 for q in qs), p2=sum(q["p"] == 2 for q in qs),
                               p3=sum(q["p"] >= 3 for q in qs), k=sum(bool(q["conocido"]) for q in qs)), "",
          tx["uso"], ""]
    for g in grupos:
        md += [f"## {g['letra']}. {g['nombre']}", ""]
        for q in g["qs"]:
            md.append(f"**{q['codigo']}. {q[idioma]}** `P{q['p']}` `{q['id']}`")
            md.append(f"_{tx['formato']}: {fmt[q['formato']][0 if idioma == 'es' else 1]}. "
                      f"{tx['afecta']}: {', '.join(x.replace('*', chr(92) + '*') for x in q['afecta'])}_")
            md.append(f"R: {q['conocido'] + ' ' + conf if q['conocido'] else ''}".rstrip() + " ")
            md.append("")
    md += [f"## {tx['notas']}", "", "R: ", ""]
    Path(out_md).write_text("\n".join(md), encoding="utf-8")
    print(f"OK {out_md} | {len(qs)} preguntas en {len(grupos)} bloques | P1: {sum(q['p'] == 1 for q in qs)} | "
          f"previas del contexto: {sum(bool(q['conocido']) for q in qs)}")

    if out_eml:
        m = bpe()
        to = cfg.get("para") or m.DEFAULT_TO
        g_html, g_text = m.greeting(to, idioma)
        intro = tx["intro"].format(titulo=titulo)
        secs_html, t = [], [g_text, "", intro, "", tx["clave"], ""]
        conocidas = [q for q in qs if q["conocido"]]
        n = 0
        if conocidas:
            n += 1
            lis = "".join('<li style="%s;margin:0 0 2px">%s <b>%s</b></li>'
                          % (m.FONT, html.escape(q[idioma]), html.escape(q["conocido"])) for q in conocidas)
            secs_html.append(m.section_html(tx["entendemos"],
                                            '<ul style="margin:3px 0 0 18px;padding-left:14px">%s</ul>' % lis))
            t += [f"  {n}.  {tx['entendemos']}", ""] + [f"     *   {q[idioma]} {q['conocido']}" for q in conocidas] + [""]
        for g in grupos:
            items = [q[idioma] + (" *" if q["p"] == 1 else "") for q in g["qs"] if not q["conocido"]]
            if not items:
                continue
            n += 1
            secs_html.append(m.section_html(g["nombre"], m.ul_html(items)))
            t += [f"  {n}.  {g['nombre']}", ""] + ["     *   " + x for x in items] + [""]
        t.append("Regards,")
        body = (f'<p style="margin:0;line-height:1.25">{g_html}</p>\n'
                f'<p style="margin:0 0 8px;line-height:1.25">{html.escape(intro)}</p>\n'
                f'<p style="margin:0 0 8px;line-height:1.25"><i>{html.escape(tx["clave"])}</i></p>\n'
                f'<ol start="1" style="margin:9px 0 5px 22px;padding-left:18px">\n' + "\n".join(secs_html) +
                '\n</ol>\n<p style="margin:8px 0 0;line-height:1.25">Regards,</p>')
        msg = m.make_message(to, cfg.get("cc"), tx["subject"].format(titulo=titulo), "\n".join(t) + "\n",
                             m.html_page(body, idioma))
        Path(out_eml).write_bytes(msg.as_bytes())
        print(f"OK {out_eml} | Asunto: {msg['Subject']} | Para: {msg['To']}")


def parse(path):
    text = Path(path).read_text(encoding="utf-8")
    meta = {}
    fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if fm:
        for ln in fm.group(1).splitlines():
            if ":" in ln:
                k, v = ln.split(":", 1)
                meta[k.strip()] = v.strip()
    preguntas, actual, notas, en_notas = [], None, [], False
    for ln in text.splitlines():
        m = Q_LINE.match(ln)
        if m:
            actual = {"codigo": m.group(1), "pregunta": m.group(2), "prioridad": int(m.group(3)), "id": m.group(4),
                      "respuesta": [], "en_r": False}
            preguntas.append(actual)
            en_notas = False
            continue
        if ln.startswith("## "):
            if actual:
                actual["en_r"] = False
            actual = None
            en_notas = any(ln[3:].strip().lower().endswith(x) for x in ("notas de la entrevista", "interview notes"))
            continue
        if en_notas:
            notas.append(ln[2:].strip() if ln.startswith("R:") else ln)
            continue
        if actual is None:
            continue
        if ln.startswith("R:"):
            actual["en_r"] = True
            actual["respuesta"].append(ln[2:].strip())
        elif actual["en_r"]:
            actual["respuesta"].append(ln.strip())
    for q in preguntas:
        q["respuesta"] = "\n".join(x for x in q["respuesta"] if x).strip()
        del q["en_r"]
    return meta, preguntas, "\n".join(x for x in notas if x.strip()).strip()


def check(path, out_json=None):
    meta, preguntas, notas = parse(path)
    if not preguntas:
        raise SystemExit("No se encontraron preguntas con el formato del cuestionario.")
    bank = {q["id"]: q for q in load("question-bank.json")["preguntas"]}
    idioma = meta.get("idioma", "es")
    tx = L.get(idioma, L["es"])
    respondidas, pendientes, por_confirmar = {}, [], []
    for q in preguntas:
        r = q["respuesta"]
        if r.lower().strip(" .") in PENDIENTE:
            pendientes.append(q)
            continue
        conf = any(c in r.lower() for c in CONFIRMAR)
        respondidas[q["id"]] = {"codigo": q["codigo"], "pregunta": q["pregunta"], "prioridad": q["prioridad"],
                                "respuesta": r, "por_confirmar": conf}
        if conf:
            por_confirmar.append(q)
    p1 = [q for q in pendientes if q["prioridad"] == 1]
    p2 = [q for q in pendientes if q["prioridad"] == 2]
    minimas = (p1 + [q for q in p2 if bank.get(q["id"], {}).get("minima")])[:8]
    listo = not p1

    titulo = meta.get("cliente", "") + (" " + meta["iniciativa"] if meta.get("iniciativa") else "")
    print(f"Cuestionario: {titulo} | tipos: {meta.get('tipos_proyecto') or '-'}")
    print(f"Respondidas {len(respondidas)} de {len(preguntas)} | Pendientes: P1 {len(p1)}, P2 {len(p2)}, "
          f"P3 o más {len(pendientes) - len(p1) - len(p2)} | Por confirmar: {len(por_confirmar)}")
    for titulo_lista, lista in (("Pendientes P1 (sin ellas no se estima)", p1),
                                ("Pendientes P2 (cambian horas: preguntar o registrar como supuesto)", p2),
                                ("Por confirmar (vinieron del contexto)", por_confirmar)):
        if lista:
            print(titulo_lista + ":")
            for q in lista:
                print(f"  {q['codigo']:4} {q['id']:22} {q['pregunta']}")
    if listo:
        print("Decisión: LISTO PARA ESTIMAR. Usar las respuestas como contexto (paso 1 de la estimación); "
              "las P2 pendientes van como supuestos.")
    else:
        print("Decisión: FALTAN DATOS QUE CAMBIAN HORAS. Responder solo con las preguntas mínimas:")
        print(tx["minimas"])
        for i, q in enumerate(minimas, 1):
            print(f"{i}. {q['pregunta']}")
    if out_json:
        Path(out_json).write_text(json.dumps({
            "cliente": meta.get("cliente", ""), "iniciativa": meta.get("iniciativa", ""),
            "tipos_proyecto": [t.strip() for t in meta.get("tipos_proyecto", "").split(",") if t.strip()],
            "idioma": idioma, "listo_para_estimar": listo, "respuestas": respondidas,
            "pendientes": [{"id": q["id"], "codigo": q["codigo"], "prioridad": q["prioridad"],
                            "pregunta": q["pregunta"]} for q in pendientes],
            "preguntas_minimas": [q["pregunta"] for q in minimas], "notas": notas,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"OK {out_json}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    opt = lambda f: a[a.index(f) + 1] if f in a and a.index(f) + 1 < len(a) else None
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
    if len(pos) >= 3 and pos[0] == "build":
        build(pos[1], pos[2], opt("--eml"))
    elif len(pos) >= 2 and pos[0] == "check":
        check(pos[1], opt("--json"))
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
