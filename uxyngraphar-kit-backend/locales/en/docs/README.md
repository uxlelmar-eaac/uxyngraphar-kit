# uxyngraphar-kit (English Documentation)

Single shared engine in `motor/`, governance protocol base in `governance-systems/_base/`, and ISO 639-1 locale packs in `locales/`.

## Quick Commands

- Launch panel from repo: `python3 motor/uxyngraphar.py panel` (stop with `python3 motor/uxyngraphar.py panel --close`)
- Run test suite: `python3 -W error::ResourceWarning -m unittest discover -s motor/tests -t motor/tests`
- CLI (canonical English, with Spanish 1.x aliases):
  - `python3 motor/uxyngraphar.py version`
  - `python3 motor/uxyngraphar.py validate`
  - `python3 motor/uxyngraphar.py --lang en verify --repo . --format json`
  - `python3 motor/uxyngraphar.py self-update` / `repair` / `uninstall`

## Language Selection

Set `UXYNGRAPHAR_LANG=en` (or `es`), pass `--lang en` on the CLI, or use the language selector in the panel sidebar (saved in `~/.uxyngraphar-local/casa.json`).
