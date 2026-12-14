# St. Joseph's College (Cuddalore) Chatbot

Plain Python (no Flask, no pip install) + SQLite + HTML/CSS/JavaScript. Online use: map tiles and voice need internet.

## Run it
1. Install Python from python.org (tick "Add Python to PATH").
2. Double-click `run.bat`  (Mac/Linux: `bash run.sh`)  -  or in the VS Code terminal: `python server.py`
3. The browser opens at http://localhost:8000

Nothing else to install. The database file `chatbot.db` is created automatically.

## Try
`CS fees` · `cs fees 1st sem` · `bba fees sem 2` · `ai fees` · `bba fees` · `UG fees` · `college timing enna?` · `how many blocks` · `how many students` ·
`government schemes` · `result` then `24CS001` then `2` · `where is canteen` · `nearest canteen` · `how far is library` · `where is chemistry department` · Student Login · தமிழ் button · 🎙️ / 🔊

Demo logins (FAKE data): `24CS001`, `24CS002`, `24BA001`, password `demo@123`.

## Semester-wise fees (Sem 1 / Sem 2)
The college does not publish semester-wise fee amounts online (its Fees Structure page has no numbers, the prospectus PDF is a scan).
The amounts in this project are APPROXIMATE (from public listing sites, yearly fee split 50/50). Put the OFFICIAL amounts in `seed_data.py`:
```python
SEM_FEES = {
    "bsc_cs":  (20000, 14000),     # (semester 1, semester 2)
    "bca":     (18500, 15500),
}
```
then run `python seed_data.py` and restart. Course codes are the first value in each `_c(...)` line. Add `verified=True` to hide the "approximate" note.

## Location ("where I stand")
Open **Campus Map**: search any department, block, canteen or hostel; tap **My location** to see a blue dot, distance and walking time
to every place (nearest first), and a Google Maps directions link. Chat also works: `nearest canteen`, `how far is library`, `where am i`.
Location needs `http://localhost:8000` or an `https://` link (browser rule). Map pins are placeholders around the college point: fix them as described below.

## Replace the sample data with real data
- Real students / results from the Exam Cell (CSV formats are at the top of `import_data.py`):
  `python import_data.py remove-demo`, then `python import_data.py students students.csv`, then `python import_data.py results results.csv`
- Fees, timings, strength, map pins: edit `seed_data.py`, then run `python seed_data.py` to reload.
  (Fees are approximate until you set `verified=True`. Map pins are placeholders: open the map, click the exact spot to read lat/lng.)
- To turn results off: set environment variable `RESULTS_ENABLED=false`.

## Files
```
server.py        web server + API (standard library only)
engine.py        chatbot logic (English / Tamil / Tanglish, result flow)
repo.py          SQLite database
seed_data.py     courses, fees, schemes, map pins, demo students
security.py      password hashing
import_data.py   CSV importer
templates/index.html, static/style.css, static/app.js   frontend
tests/test_engine.py                                      offline tests
```
