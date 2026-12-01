#!/usr/bin/env python3
"""Chequeo de consistencia entre el perfil, los proyectos, el sitio y los CV (PDF).

Avisa cuando:
  1. Un proyecto da dos cifras distintas en la descripción y en el caso (por ejemplo 70 % y 74 %).
  2. Un porcentaje del CV PDF no aparece en el perfil o en los proyectos (CV desactualizado).
  3. El titular o el correo del CV no coinciden con el perfil.
Sale con código 1 si hay avisos, para usarlo en la publicación si se desea.
"""
import json, re, sys
from pathlib import Path
import pypdf

ROOT = Path(__file__).resolve().parents[1]
PCT = re.compile(r"(\d+(?:[.,]\d+)?)\s?%")

def norm(v):
    return v.replace(",", ".")

PM = re.compile(r"±\s*\d+(?:[.,]\d+)?\s?%")

def pcts(text):
    text = PM.sub("", text or "")  # «74 ± 3 %»: el ± no es una cifra nueva
    return {norm(m.group(1)) for m in PCT.finditer(text)}

def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))

def pdf_text(p):
    return " ".join(pg.extract_text() or "" for pg in pypdf.PdfReader(str(ROOT / p)).pages)

def main():
    issues = []
    prof = load("silver/data/profile.json")
    projs = load("silver/data/projects.json")["projects"]
    json_pcts = set()
    for x in projs:
        desc = x.get("description", "") + " " + (x.get("case", {}) or {}).get("result", "")
        json_pcts |= pcts(desc)
        d, c = pcts(x.get("description", "")), pcts((x.get("case", {}) or {}).get("result", ""))
        if d - c and c:
            issues.append(f"Proyecto «{x['title']}»: la descripción dice {sorted(d)} pero el caso no incluye {sorted(d - c)}.")
    json_pcts |= pcts(prof.get("summary", "")) | pcts(json.dumps(prof.get("experience", []), ensure_ascii=False))
    json_pcts |= pcts(json.dumps(prof.get("projects", []), ensure_ascii=False))
    for pdf in ["silver/assets/docs/CV_Juan_Sebastian_Sanchez.pdf", "silver/assets/docs/CV_Juan_Sebastian_Sanchez_EN.pdf"]:
        t = pdf_text(pdf)
        extra = pcts(t) - json_pcts
        for v in sorted(extra):
            issues.append(f"{Path(pdf).name}: el CV muestra {v} % que no existe en el perfil o los proyectos.")
        if prof["email"] not in t:
            issues.append(f"{Path(pdf).name}: el correo del perfil no aparece en el CV.")
    t = pdf_text("silver/assets/docs/CV_Juan_Sebastian_Sanchez.pdf")
    if prof["headline"] not in t:
        issues.append("El titular del perfil no coincide con el del CV en español.")
    if issues:
        print(f"{len(issues)} aviso(s) de consistencia:")
        for i in issues:
            print("  -", i)
        sys.exit(1)
    print("Consistencia: sin avisos")

if __name__ == "__main__":
    main()
