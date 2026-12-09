---
description: Project guardrails for PKM 2026 LaTeX proposal (laporan/) and Power Grid Sawah software (software/)
---

# Project Guardrails: Smart Integrated Power Grid & Bug Preventer

## 1. Proposal LaTeX (`laporan/`)
- Always compile and verify from `laporan/` before committing:
  `cd laporan && python3 build.py && python3 verify.py --require-log`
- Enforce zero style violations in `laporan/sections/` and `laporan/appendices/`:
  - Never use em-dash (`—`) or triple-dash (`---`) in prose.
  - Never use banned hype words: `kritis`, `revolusioner`, `fundamental`, `ekstrim`, `mutakhir`, `terobosan`, `game-changer`.
  - Keep `Overfull \hbox` count and LaTeX reference/error warnings at `0`.
- Respect LPPM UNAIR word limits: Ringkasan <= 500 words, Pendahuluan <= 1.000 words, Gambaran IPTEKS <= 500 words.
- When embedding external/simulator diagrams (e.g., Cirkit wiring schematics), always note explicitly that final electrical ratings follow the engineering baseline in Lampiran A, B, and C.1 (SLD).

## 2. Software & CI (`software/`)
- Always run the full 31-test suite from `software/`:
  `cd software && python3 -m unittest discover -s backend/tests -v`
- Never let Node.js runtime tests open real TCP connections to non-loopback hosts (such as `192.168.4.1`); stub non-loopback `fetch` so GitHub Actions runners never hang.
- Default local simulator port is `8000` (`software/backend/app/main.py`).
- Never commit `*.keystore`, `*.apk.idsig`, `android-app/build/`, `__pycache__/`, or `backend/data/*.db`.
- If `software/dashboard.html` changes, re-sync `firmware/esp32_master/data/index.html` and both v2.5 APKs using `software/android-app/build_apk.sh` with `KEYSTORE_PASS` env var.

## 3. GitHub Release & CI Sync
- After pushing proposal PDF changes to `main`, update the attached PDF on the active GitHub Release (`v2.5`) and verify GitHub Actions CI completes green.
