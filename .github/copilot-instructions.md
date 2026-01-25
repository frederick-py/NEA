<!-- Copilot instructions for contributors and AI coding agents -->
# Project-specific Copilot instructions

These instructions describe the minimal, discoverable knowledge an AI coding agent needs to be productive in this codebase.

1) Big-picture architecture
- Single-process Flask app serving server-side templates: main entry is `Web Page/app.py` (runs on port 8000 by default, `debug=True`).
- Data layer is file-backed: product data is loaded at startup from CSVs in `Web Page/` (`frames.csv`, `batteries.csv`, `kits.csv`) using `pandas.read_csv`.
- Static assets (images, fonts) live under `Web Page/static/`. Templates call `url_for('static', filename=...)` using paths relative to `static/` (e.g. `ProductImages/Frame1XX.png`).
- Templates are Jinja2 in `Web Page/templates/` with the primary interactive page `create-page2.html` driving form-based state transitions (frame → battery → kit).

2) Important files and patterns (refer to them in fixes/changes)
- `Web Page/app.py` — routes: `/` (home), `/create-page2`, `/submitFrame`, `/submitBattery`, `/submitKit`. Routes build dictionaries from CSV rows and pass them to templates.
- `Web Page/templates/create-page2.html` — the interactive UI. It relies on hidden `<input>` fields to persist state across POSTs (for example: `image`, `frame_with_battery`, `frame_with_battery_kit`, `product_name`, etc.).
- `Web Page/static/ProductImages/` — image naming conventions used across the app: `Frame1.png`, `Frame1X.png`, `Frame1XX.png`, `Battery1.png`. Templates expect filenames like `ProductImages/Frame1XX.png` when calling `url_for('static', filename=...)`.
- `Web Page/frames.csv`, `Web Page/batteries.csv`, `Web Page/kits.csv` — canonical column names referenced in code (examples):
  - frames.csv: `product_name`, `brand`, `product_size`, `product_price` (code accesses via `df.loc[index, 'product_name']`, etc.)
  - batteries.csv: `name`, `voltage`, `bms_rating`, `ID`, `price`
  - kits.csv: `kit_name`, `voltage`, `ID`, `price`, `motor_power`, `controller_amp`, `controller_type`, `display_type`, `wheel_size`, `features`
- Data extraction helper scripts are in `Database/Extraction Files/Frame Images/product_images/` (e.g. `Data Extraction.py`, `DataExtractionB.py`, `DataExtractionK.py`). These are utilities that populate or transform product images / CSVs.

3) Developer workflows & commands (PowerShell examples)
- Run locally (recommended: create venv first):
```powershell
cd 'C:\Users\Shm04\OneDrive\Desktop\NEA\Web Page'
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install flask pandas
python app.py
```
- App runs by default at `http://127.0.0.1:8000/` (see `app.run(..., port=8000)` in `app.py`).
- If you add dependencies, create a `requirements.txt` with `pip freeze > requirements.txt` and commit it.

4) Project-specific conventions and gotchas
- State is passed between steps using hidden form inputs in `create-page2.html`. When changing a route or template, ensure every form that moves the user forward includes the same hidden values (e.g. `frame_with_battery_kit`) or subsequent steps will receive `None` and templates calling `url_for('static', filename=...)` will request `/static/None`.
- Image file paths passed to templates are strings relative to the `static/` folder (not absolute filesystem paths). Always use the same `ProductImages/...` prefix when constructing image filenames.
- CSV-backed data is loaded at import time. Changes to CSV files require restarting the Flask process to take effect.
- There is no database or migrations in this repo — treat CSVs as source-of-truth for product lists.

5) Integration points and expectations for changes
- Adding a new product or image: add CSV row in the appropriate CSV and place image under `Web Page/static/ProductImages/` using the naming pattern the code expects (inspect `app.py` to see which filenames are referenced).
- When adding new fields to CSVs, update `app.py` where `df.loc[...]` is used and update templates to render the new fields.

6) Debugging tips specific to this codebase
- If you see logs like `GET /static/None HTTP/1.1\" 404`, inspect the template hidden inputs and the route that renders the template to find which variable is missing (the template usually passes `frame_with_battery_kit`, `frame_with_battery`, and `image` as hidden inputs).
- Use browser DevTools -> Network / Elements to inspect form payloads to confirm hidden fields are present and hold valid `ProductImages/...` strings.
- Add temporary logging in `app.py` (e.g. `print('submitted frame_with_battery_kit=', frame_with_battery_kit)`) to trace values across requests.

7) Examples (copyable)
- Correct image URL usage in templates:
```jinja
<img src="{{ url_for('static', filename=image) }}" alt="{{ product_name }}">
```
- Preserve `frame_with_battery_kit` in forms (example from `create-page2.html`):
```html
<input type="hidden" name="frame_with_battery_kit" value="{{ frame_with_battery_kit }}">
```

8) When to ask the maintainer
- If you need persistent server-side state (sessions, DB) — this repo currently uses stateless POST form flow with CSVs; discuss schema and migration plans before introducing a database.

If anything in these notes is unclear or you want more detail about a specific route, template, or CSV schema, tell me which file or workflow and I will expand the instruction set or add examples.
