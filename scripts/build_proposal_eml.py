"""Genera el EML de la propuesta con el formato Outlook de referencia y valida su contenido.

Uso:
  python -I build_proposal_eml.py <propuesta.json> <salida.eml> [--check-links]

Formato de texto dentro del JSON:
  - Enlaces: [texto](https://...)
  - Celdas y detalles: string o lista de líneas. "" agrega una línea en blanco;
    "+ texto" agrega un sub-ítem con sangría.
  - "idioma": "es" (por defecto) o "en". Cambia asunto, saludo, intro, títulos, encabezados y validaciones.
  - "iniciativa" (opcional) se agrega al asunto: "<cliente> <iniciativa>: ...".
  - "proyecto_en_curso" o "sin_handover": la propuesta no exige la fase de handover
    (y con proyecto_en_curso tampoco la fase de entendimiento).
Ver assets/example-proposal.json.
"""
import html
import json
import math
import re
import sys
import urllib.request
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import formataddr, formatdate
from pathlib import Path

LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
FONT = "font-family:Aptos,Arial,sans-serif;font-size:11pt;color:rgb(0,0,0);line-height:1.25"
CELL = "border:1px solid rgb(191,191,191);padding:4px 6px;vertical-align:top;line-height:1.2"
TH = CELL + ";text-align:left;background-color:rgb(242,242,242);font-weight:bold"
TD = CELL + ";text-align:left"
TABLE = ('<table role="presentation" style="border-collapse:collapse;border-spacing:0;margin:5px 0 8px;'
         'font-family:Aptos,Arial,sans-serif;font-size:11pt;line-height:1.2;color:rgb(0,0,0)">')
DEFAULT_TO = [{"nombre": "", "email": "destinatario@dynatrace.com"}]

TEXTS = {
    "es": {
        "subject": "{titulo}: Estimación de esfuerzo, horas y entregables",
        "hello": "Hola", "and": "y", "greet_end": ":", "greet_alone": "Hola,",
        "intro": "Comparto la propuesta de servicios técnicos Dynatrace para {cliente}.",
        "close": "Regards,",
        "secs": ["Resumen del contexto", "Alcance", "Prerrequisitos para iniciar", "Plan, fases y estrategia",
                 "Entregables", "Riesgos y mitigación", "No incluido", "Supuestos de estimación"],
        "h_fases": ["Fase", "Estrategia y actividades a alto nivel", "Duración (h)"],
        "h_ent": ["Entregable", "Detalle", "Valor aportado"],
        "h_rie": ["Riesgo", "Impacto", "Mitigación breve"],
        "valor": "Valor", "impacto": "Impacto", "mitigacion": "Mitigación",
        "first_phase": "1. Entendimiento", "decimal": ",",
    },
    "en": {
        "subject": "{titulo}: Effort, hours and deliverables estimate",
        "hello": "Hi", "and": "and", "greet_end": ",", "greet_alone": "Hi,",
        "intro": "Please find below the Dynatrace technical services proposal for {cliente}.",
        "close": "Regards,",
        "secs": ["Context summary", "Scope", "Prerequisites", "Plan, phases and strategy",
                 "Deliverables", "Risks and mitigation", "Out of scope", "Estimation assumptions"],
        "h_fases": ["Phase", "High-level strategy and activities", "Duration (h)"],
        "h_ent": ["Deliverable", "Detail", "Value"],
        "h_rie": ["Risk", "Impact", "Mitigation"],
        "valor": "Value", "impacto": "Impact", "mitigacion": "Mitigation",
        "first_phase": "1. Understanding", "decimal": ".",
    },
}
REQUIRED = ["cliente", "resumen", "alcance", "prerrequisitos", "fases", "entregables", "riesgos", "no_incluido"]


def inline_html(s):
    out, pos = [], 0
    for m in LINK.finditer(s):
        out.append(html.escape(s[pos:m.start()], quote=False))
        out.append('<a href="%s" style="color:rgb(5,99,193)"><u>%s</u></a>'
                   % (html.escape(m.group(2)), html.escape(m.group(1), quote=False)))
        pos = m.end()
    out.append(html.escape(s[pos:], quote=False))
    return "".join(out)


def inline_text(s):
    return LINK.sub(lambda m: "%s<%s>" % (m.group(1), m.group(2)), s)


def lines(v):
    return v if isinstance(v, list) else [v]


def cell_html(v, align="left", nowrap=False):
    style = TD.replace("text-align:left", "text-align:" + align) + (";white-space:nowrap" if nowrap else "")
    divs = []
    for ln in lines(v):
        if ln == "":
            divs.append("<div><br></div>")
        elif ln.startswith("+ "):
            divs.append("<div>&nbsp;&nbsp;+ %s</div>" % inline_html(ln[2:]))
        else:
            divs.append("<div>%s</div>" % inline_html(ln))
    return '<td style="%s">%s</td>' % (style, "".join(divs))


def table_html(headers, rows, total=None):
    s = [TABLE, "<tbody><tr>"]
    s += ['<th style="%s">%s</th>' % (TH, html.escape(h)) for h in headers]
    s.append("</tr>")
    for r in rows:
        s.append("<tr>%s</tr>" % "".join(r))
    if total is not None:
        s.append('<tr><td style="%s"><b>Total</b></td><td style="%s"></td><td style="%s"><b>%s</b></td></tr>'
                 % (TD, TD, TD.replace("text-align:left", "text-align:right"), total))
    s.append("</tbody></table>")
    return "".join(s)


def ul_html(items):
    lis = "".join('<li style="%s;margin:0 0 2px">%s</li>' % (FONT, inline_html(i)) for i in items)
    return '<ul style="margin:3px 0 0 18px;padding-left:14px">%s</ul>' % lis


def section_html(title, body):
    return ('<li style="%s;margin:0 0 8px"><p style="margin:0"><b>%s</b></p>%s</li>'
            % (FONT, html.escape(title), body))


def fmt_h(x, idioma="es"):
    s = str(int(x)) if float(x).is_integer() else str(x)
    return s.replace(".", TEXTS.get(idioma, TEXTS["es"])["decimal"])


def greeting(to, idioma="es"):
    tx = TEXTS.get(idioma, TEXTS["es"])
    named = [r for r in to if r.get("nombre")]
    if not named:
        return tx["greet_alone"], tx["greet_alone"]
    h = ['<a href="mailto:%s">@%s</a>' % (html.escape(r["email"]), html.escape(r["nombre"])) for r in named]
    t = ["@%s" % r["nombre"] for r in named]
    join = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " %s " % tx["and"] + xs[-1]
    return "%s %s%s" % (tx["hello"], join(h), tx["greet_end"]), "%s %s%s" % (tx["hello"], join(t), tx["greet_end"])


def html_page(body, idioma="es"):
    return f"""<!doctype html>
<html lang="{idioma}">
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
<style type="text/css">p{{margin-top:0;margin-bottom:0}} table{{mso-table-lspace:0pt;mso-table-rspace:0pt}}</style>
</head>
<body dir="ltr" style="margin:0;padding:0;background-color:rgb(255,255,255);{FONT};text-align:left">
{body}
</body>
</html>
"""


def make_message(to, cc, subject, body_text, body_html):
    msg = EmailMessage(policy=SMTP)
    msg["To"] = ", ".join(formataddr((r.get("nombre", ""), r["email"])) for r in to)
    if cc:
        msg["Cc"] = ", ".join(formataddr((r.get("nombre", ""), r["email"])) for r in cc)
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=True)
    msg["MIME-Version"] = "1.0"
    msg["X-Unsent"] = "1"
    msg.set_content(body_text, charset="utf-8")
    msg.add_alternative(body_html, subtype="html", charset="utf-8")
    return msg


def validate(p, total, errors, warnings):
    idioma = p.get("idioma", "es")
    tx = TEXTS[idioma]
    words = lambda s: len(inline_text(s).split())
    if words(p["resumen"]) > 40:
        errors.append("Resumen supera 40 palabras (%d)" % words(p["resumen"]))
    if words(p["alcance"]) > 45:
        errors.append("Alcance supera 45 palabras (%d)" % words(p["alcance"]))
    if not re.search(r"(^|\s)%s h\b" % re.escape(fmt_h(total, idioma)), p["alcance"]):
        errors.append("El alcance no menciona el total exacto: %s h" % fmt_h(total, idioma))
    fases = p["fases"]
    en_curso = p.get("proyecto_en_curso", False)
    sin_ho = en_curso or p.get("sin_handover", False)
    nombre = lambda f: " ".join(lines(f["nombre"]))
    if not en_curso and not nombre(fases[0]).startswith(tx["first_phase"]):
        errors.append("La primera fase debe empezar con '%s...'" % tx["first_phase"])
    if not sin_ho:
        if "handover" not in nombre(fases[-1]).lower():
            errors.append("La última fase debe ser de documentación y handover")
        else:
            resto = sum(f["horas"] for f in fases[:-1])
            calc = max(2, math.floor(resto * 0.07))
            ho = fases[-1]["horas"]
            if ho != calc and not p.get("handover_fijado_por_usuario", False):
                errors.append("Handover = %s h; la regla da floor(7 %% × %s) = %s h" % (ho, fmt_h(resto), calc))
            if "%" in " ".join(lines(fases[-1]["actividades"])):
                errors.append("La fase de handover no debe mostrar porcentaje")
    for f in fases:
        if not isinstance(f["horas"], (int, float)) or f["horas"] <= 0:
            errors.append("Horas inválidas en %s" % nombre(f))
        if isinstance(f["horas"], float) and not f["horas"].is_integer():
            warnings.append("%s usa horas no enteras (%s)" % (nombre(f), f["horas"]))
    if not p.get("riesgos"):
        warnings.append("Sin riesgos")
    for key in ("prerrequisitos", "entregables", "no_incluido", "supuestos"):
        if not p.get(key):
            warnings.append("Sección vacía: %s" % key)
    texto = json.dumps(p, ensure_ascii=False)
    if " · " in texto:
        warnings.append("La propuesta usa ' · ' como separador; usar ' - ', ' / ' o ' | '")


def check_links(p):
    urls = sorted(set(m.group(2) for m in LINK.finditer(json.dumps(p, ensure_ascii=False))))
    bad = []
    for u in urls:
        try:
            req = urllib.request.Request(u, method="GET", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                if r.status >= 400:
                    bad.append((u, r.status))
        except Exception as e:  # noqa: BLE001
            bad.append((u, str(e)[:80]))
    return urls, bad


def build(p):
    idioma = p.get("idioma", "es")
    tx = TEXTS[idioma]
    total = sum(f["horas"] for f in p["fases"])
    to = p.get("para") or DEFAULT_TO
    g_html, g_text = greeting(to, idioma)
    cliente = p["cliente"]
    titulo = cliente + (" " + p["iniciativa"] if p.get("iniciativa") else "")
    intro = p.get("intro", tx["intro"].format(cliente=cliente))
    cierre = p.get("cierre", tx["close"])
    s = tx["secs"]

    fase_rows = [[cell_html(f["nombre"], nowrap=True), cell_html(f["actividades"]),
                  cell_html(fmt_h(f["horas"], idioma), align="right")] for f in p["fases"]]
    ent_rows = [[cell_html(e["entregable"]), cell_html(e["detalle"]), cell_html(e["valor"])] for e in p["entregables"]]
    rie_rows = [[cell_html(r["riesgo"]), cell_html(r["impacto"]), cell_html(r["mitigacion"])] for r in p["riesgos"]]
    nota = ('<p style="margin:0">%s</p>' % inline_html(p["nota_fases"])) if p.get("nota_fases") else ""

    secs = [
        (s[0], '<p style="margin:0">%s</p>' % inline_html(p["resumen"])),
        (s[1], '<p style="margin:0">%s</p>' % inline_html(p["alcance"])),
        (s[2], ul_html(p["prerrequisitos"])),
        (s[3], table_html(tx["h_fases"], fase_rows, fmt_h(total, idioma)) + nota),
        (s[4], table_html(tx["h_ent"], ent_rows)),
        (s[5], table_html(tx["h_rie"], rie_rows)),
        (s[6], ul_html(p["no_incluido"])),
    ]
    if p.get("supuestos"):
        secs.append((s[7], ul_html(p["supuestos"])))

    body_html = html_page(f"""<p style="margin:0;line-height:1.25">{g_html}</p>
<p style="margin:0 0 8px;line-height:1.25">{inline_html(intro)}</p>
<ol start="1" style="margin:9px 0 5px 22px;padding-left:18px;background-color:rgb(255,255,255)">
{chr(10).join(section_html(t, b) for t, b in secs)}
</ol>
<p style="margin:8px 0 0;line-height:1.25">{html.escape(cierre)}</p>""", idioma)

    t = [g_text, "", intro, ""]
    n = 0

    def head(title):
        nonlocal n
        n += 1
        t.extend(["  %d.  %s" % (n, title), ""])
    head(s[0]); t += [inline_text(p["resumen"]), ""]
    head(s[1]); t += [inline_text(p["alcance"]), ""]
    head(s[2]); t += ["     *   " + inline_text(x) for x in p["prerrequisitos"]] + [""]
    head(s[3])
    for f in p["fases"]:
        t.append("%s | %s h" % (" ".join(lines(f["nombre"])), fmt_h(f["horas"], idioma)))
        t += ["    " + inline_text(x) if x else "" for x in lines(f["actividades"])]
    t += ["Total | %s h" % fmt_h(total, idioma), ""]
    if p.get("nota_fases"):
        t += [inline_text(p["nota_fases"]), ""]
    head(s[4])
    for e in p["entregables"]:
        t.append("- %s: %s %s: %s" % (inline_text(e["entregable"]),
                                      " ".join(inline_text(x) for x in lines(e["detalle"]) if x),
                                      tx["valor"], inline_text(e["valor"])))
    t.append("")
    head(s[5])
    for r in p["riesgos"]:
        t.append("- %s %s: %s %s: %s" % (inline_text(r["riesgo"]), tx["impacto"], inline_text(r["impacto"]),
                                         tx["mitigacion"],
                                         " ".join(inline_text(x) for x in lines(r["mitigacion"]) if x)))
    t.append("")
    head(s[6]); t += ["     *   " + inline_text(x) for x in p["no_incluido"]] + [""]
    if p.get("supuestos"):
        head(s[7]); t += ["     *   " + inline_text(x) for x in p["supuestos"]] + [""]
    t += [cierre]
    body_text = "\n".join(t) + "\n"

    subject = p.get("asunto") or tx["subject"].format(titulo=titulo)
    return make_message(to, p.get("cc"), subject, body_text, body_html), total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    p = json.loads(src.read_text(encoding="utf-8"))
    faltan = [k for k in REQUIRED if k not in p]
    if faltan:
        print("ERROR: faltan campos obligatorios: " + ", ".join(faltan))
        sys.exit(1)
    if p.get("idioma", "es") not in TEXTS:
        print("ERROR: idioma no soportado: %s (usar es o en)" % p["idioma"])
        sys.exit(1)
    msg, total = build(p)
    errors, warnings = [], []
    validate(p, total, errors, warnings)
    if "--check-links" in sys.argv:
        urls, bad = check_links(p)
        print("Enlaces revisados: %d" % len(urls))
        errors += ["Enlace no disponible: %s (%s)" % b for b in bad]
    for w in warnings:
        print("AVISO:", w)
    if errors:
        for e in errors:
            print("ERROR:", e)
        sys.exit(1)
    out.write_bytes(msg.as_bytes())
    idioma = p.get("idioma", "es")
    print("OK %s | Asunto: %s | Para: %s | Total: %s h | Fases: %s"
          % (out, msg["Subject"], msg["To"], fmt_h(total, idioma),
             " + ".join(fmt_h(f["horas"], idioma) for f in p["fases"])))


if __name__ == "__main__":
    main()
