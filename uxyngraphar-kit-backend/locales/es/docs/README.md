# Carpeta `spanish/`

Fuente del producto en español: motor, catálogo `_base` y scripts de desarrollo.

```text
spanish/
  readme.uxyn.md                 # este mapa
  AGENTES.md / AGENTS.md    # cómo trabajar aquí (agentes)
  panel · probar · parar    # entrada diaria desde el repo
  sistemas-de-gobernanza/   # catálogo fuente (_base = protocolo)
  motor/                    # herramienta + panel + instalador
    readme.uxyn.md · VERSION · CHANGELOG.md · ARQUITECTURA.md
    uxyngraphar.py           # entrada CLI
    fachadas/<área>/         # fachadas públicas (import estable)
    docs/ · common/config/
    modules/                # código por área
    distribucion/           # fachadas del instalador
    web/ · pruebas/ · skills/
```

## Empezar

- Panel: `python3 motor/uxyngraphar.py panel` (cerrar con `python3 motor/uxyngraphar.py panel --cerrar`)
- Pruebas: `python3 -W error::ResourceWarning -m unittest discover -s motor/tests -t motor/tests`
- Agentes: [`AGENTES.md`](AGENTES.md)
- Motor (contrato, instalación, catálogo): [`motor/readme.uxyn.md`](../../../motor/readme.uxyn.md)
- Arquitectura del código: [`motor/ARQUITECTURA.md`](../../../motor/ARQUITECTURA.md)
- Protocolo de sistemas: [`sistemas-de-gobernanza/_base/`](../../../governance-systems/_base/)

La gobernanza **instalada** del kit vive en `.uxyngraphar/` (raíz del repo), no aquí.
