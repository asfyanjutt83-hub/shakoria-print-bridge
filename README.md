# Shakoria Print Bridge (Phase 1)

Standalone Windows local & Wi-Fi 80mm thermal receipt printing service for **Shakoria POS**.

## Quick Start (Phase 1)

1. Copy `config.example.json` to `config.json` and adjust `default_printer`, `driver_mode` (`raw` or `gdi`), and `allowed_origins` as needed.
2. Run tests:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -v
   ```
3. List Windows printers:
   ```powershell
   .\.venv\Scripts\python.exe scripts\test_print.py --mode raw --list-only
   ```
4. Start the Print Bridge server:
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 9100
   ```
