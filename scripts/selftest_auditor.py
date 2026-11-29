#!/usr/bin/env python3
"""Self-test del auditor: rompe cada invariante, confirma deteccion, restaura."""
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent


def run():
    r = subprocess.run([sys.executable, "scripts/audit_consistency.py"], cwd=ROOT, capture_output=True, text=True)
    return r.returncode, r.stdout


def scenario(name, target, transform, expect):
    # Leer/escribir en bytes: `read_text` normaliza CRLF a LF y al restaurar
    # dejaba el archivo "modificado" aunque el contenido fuera identico.
    raw = target.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    original = raw.decode("utf-8").replace("\r\n", "\n")
    target.write_bytes(transform(original).replace("\n", nl).encode("utf-8"))
    try:
        code, out = run()
        ok = expect in out and code == 1
        print(f"[{name}] detectado={ok} (exit {code})")
        if not ok:
            print(out[-400:])
        return ok
    finally:
        target.write_bytes(raw)


def main():
    results = []

    # INV-1: romper una expresion dinamica en home.html
    home = ROOT / "_layouts" / "home.html"
    results.append(scenario(
        "INV-1", home,
        lambda t: t.replace("las {{ site.data.entities | size }} entidades", "las 19 entidades"),
        "INV-1",
    ))

    # INV-9: quitar una fuente del YAML (divergencia con el fallback)
    fuentes = ROOT / "_data" / "fuentes.yml"
    results.append(scenario(
        "INV-9", fuentes,
        lambda t: t.replace('\n- name: "La Tribuna"\n  url: "https://www.latribuna.com.py/arc/outboundfeeds/rss/"', "\n"),
        "INV-9",
    ))

    # INV-10: sacar AGENTS.md del exclude
    config = ROOT / "_config.yml"
    results.append(scenario(
        "INV-10", config,
        lambda t: t.replace("  - AGENTS.md\n", ""),
        "INV-10",
    ))

    # INV-11: fecha de hito con formato invalido
    art = ROOT / "_posts" / "2026-09-16-los-contratos-secretos-de-ande.md"
    results.append(scenario(
        "INV-11", art,
        lambda t: t.replace('  - fecha: "2026-09-17"', '  - fecha: "17/09/2026"'),
        "INV-11",
    ))

    # INV-12: termino de glosario sin 'termino'
    results.append(scenario(
        "INV-12", art,
        lambda t: t.replace('    termino: "Power to X"', '    termino: ""'),
        "INV-12",
    ))

    # INV-13: caso sin 'texto' (se renombra la clave)
    results.append(scenario(
        "INV-13", art,
        lambda t: t.replace('    texto: "41 empresas', '    textoX: "41 empresas'),
        "INV-13",
    ))

    # INV-14: entrada de directorio sin 'descripcion' (se renombra la clave)
    results.append(scenario(
        "INV-14", art,
        lambda t: t.replace('    descripcion: "Grandes Consumidores', '    descripcionX: "Grandes Consumidores'),
        "INV-14",
    ))

    # INV-15: articulo YA publicado como texto plano bajo 'Próximamente'
    # (sin post_url). Es el caso que quedó sin detectar en nov-2026.
    pilar = ROOT / "ia-en-paraguay.markdown"
    results.append(scenario(
        "INV-15", pilar,
        lambda t: t.replace(
            "<!-- PILAR:5:FIN -->",
            "<!-- PILAR:5:FIN -->\n\n**Próximamente:**\n\n"
            "- ANDE oculta 943 MW de contratos bajo llave\n",
            1,
        ),
        "INV-15",
    ))

    code, out = run()
    print("[restaurado] estado final limpio:", "OK" in out and code == 0)
    allok = all(results) and code == 0
    print("RESULTADO:", "OK" if allok else "FALLO")
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())
