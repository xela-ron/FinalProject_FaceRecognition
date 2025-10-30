# Attendance Monitoring — Simple CLI

This repository includes a small, dependency-free Python CLI for attendance monitoring.

Files added:
- `attendance.py` — core script (usage examples below)

Quick start
1. Ensure you have Python 3.8+ installed.
2. Open a terminal in this folder.
3. Initialize the DB:

   python attendance.py init

4. Add students:

   python attendance.py add --name "Alice"
   python attendance.py add --name "Bob"

5. Mark attendance (for today by default):

   python attendance.py mark --id <student-id> --status present
   python attendance.py mark --all --status present

6. Report:

   python attendance.py report --date 2025-10-30
   python attendance.py report --id <student-id>

7. Export to CSV:

   python attendance.py export --date 2025-10-30 --out attendance-2025-10-30.csv

Notes
- The DB file `attendance_db.json` is stored in the current working directory by default.
- This script is intentionally easy to extend. If you want a web UI, I can scaffold a Flask or FastAPI app that uses the same JSON storage or a simple SQLite DB.
