# Fachadas del motor

Cada `.py` reexporta `modules/<área>/application/<mismo-nombre>` para conservar `import <nombre>`.

Están agrupadas por área. `path_motor.py` (raíz de `motor/`) añade estas carpetas a `sys.path` delante del resto.

| Área | Ejemplos |
|------|----------|
| cli | uxyngraphar, cli |
| panel | panel, rutas_panel, anotaciones |
| catalogo | catalogo, generador, importar, mis_sistemas |
| repo | repo, transaccion, protecciones |
| equipo | casa, remoto, ia_local, herramienta |
