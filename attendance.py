#!/usr/bin/env python3
"""
attendance.py

Simple CLI Attendance Monitoring System (file-backed JSON DB).

Features:
- init: create/initialize DB file
- add: add a student
- list: list students
- mark: mark attendance for a student or all students for a date
- report: show attendance for a date or summary per student
- export: export attendance for a date as CSV

This is intentionally lightweight and dependency-free (uses stdlib only).

Usage examples (after saving):
  python attendance.py init
  python attendance.py add --name "Alice"
  python attendance.py add --name "Bob"
  python attendance.py mark --date 2025-10-30 --id <student-id> --status present
  python attendance.py mark --date 2025-10-30 --all present
  python attendance.py report --date 2025-10-30
  python attendance.py export --date 2025-10-30 --out day.csv

DB file: attendance_db.json (created in the script's working directory by default)
"""

import argparse
import csv
import datetime
import json
import os
import sys
import uuid
from typing import Dict, Any, Optional

# GUI dependencies will be optional. The GUI uses OpenCV and face_recognition if installed.
try:
    import tkinter as tk
    from tkinter import simpledialog, messagebox
except Exception:
    tk = None

DB_FILENAME = 'attendance_db.json'


def load_db(path: str = DB_FILENAME) -> Dict[str, Any]:
    if not os.path.exists(path):
        return {'students': {}, 'attendance': {}}
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_db(db: Dict[str, Any], path: str = DB_FILENAME) -> None:
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(db, f, indent=2, ensure_ascii=False)


def init_db(path: str = DB_FILENAME) -> None:
    if os.path.exists(path):
        print(f"DB already exists at {path}")
        return
    db = {'students': {}, 'attendance': {}}
    save_db(db, path)
    print(f"Initialized empty DB at {path}")


def add_student(name: str, student_id: Optional[str] = None, path: str = DB_FILENAME) -> str:
    db = load_db(path)
    if student_id is None:
        student_id = str(uuid.uuid4())[:8]
    if student_id in db['students']:
        raise ValueError('student id already exists')
    db['students'][student_id] = {'id': student_id, 'name': name}
    save_db(db, path)
    print(f"Added student {name} (id: {student_id})")
    return student_id


def list_students(path: str = DB_FILENAME) -> None:
    db = load_db(path)
    students = db.get('students', {})
    if not students:
        print('No students found')
        return
    print('Students:')
    for sid, s in students.items():
        print(f" - {sid}: {s.get('name')}")


def mark_attendance(date: str, student_id: Optional[str], status: str, all_students: bool = False, path: str = DB_FILENAME) -> None:
    db = load_db(path)
    students = db.get('students', {})
    attendance = db.setdefault('attendance', {})
    day = attendance.setdefault(date, {})
    if all_students:
        for sid in students.keys():
            day[sid] = status
        print(f"Marked {len(students)} students as '{status}' for {date}")
    else:
        if student_id not in students:
            print(f"Student id {student_id} not found")
            return
        day[student_id] = status
        print(f"Marked student {student_id} as '{status}' for {date}")
    save_db(db, path)


def report(date: Optional[str], student_id: Optional[str], path: str = DB_FILENAME) -> None:
    db = load_db(path)
    students = db.get('students', {})
    attendance = db.get('attendance', {})
    if date:
        day = attendance.get(date, {})
        print(f"Attendance for {date}:")
        for sid, s in students.items():
            st = day.get(sid, 'absent')
            print(f" - {sid} ({s.get('name')}): {st}")
    elif student_id:
        print(f"Attendance summary for {student_id}: {students.get(student_id, {}).get('name')}")
        counts = {'present':0, 'absent':0, 'late':0}
        for d, day in attendance.items():
            st = day.get(student_id, 'absent')
            counts[st] = counts.get(st, 0) + 1
        print(f"Present: {counts['present']}, Late: {counts['late']}, Absent: {counts['absent']}")
    else:
        # summary for all students
        print('Attendance summary (per student):')
        for sid, s in students.items():
            counts = {'present':0, 'absent':0, 'late':0}
            for d, day in attendance.items():
                st = day.get(sid, 'absent')
                counts[st] = counts.get(st, 0) + 1
            print(f" - {sid} ({s.get('name')}): Present={counts['present']}, Late={counts['late']}, Absent={counts['absent']}")


def export_csv(date: str, out: str, path: str = DB_FILENAME) -> None:
    db = load_db(path)
    students = db.get('students', {})
    attendance = db.get('attendance', {})
    day = attendance.get(date, {})
    with open(out, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['student_id', 'name', 'status'])
        for sid, s in students.items():
            st = day.get(sid, 'absent')
            writer.writerow([sid, s.get('name'), st])
    print(f"Exported {len(students)} rows to {out}")


def ensure_records(db: Dict[str, Any]) -> None:
    # ensure backward-compatible DB keys
    if 'records' not in db:
        db['records'] = []
    if 'encodings' not in db:
        db['encodings'] = {}


def run_gui(path: str = DB_FILENAME) -> None:
    """Simple Tkinter GUI for face registration and recognition.

    Requires: opencv-python, face_recognition, openpyxl (optional for Excel export)
    If dependencies are missing, the UI will show installation instructions.
    """
    if tk is None:
        print('Tkinter not available in this Python environment.')
        return

    # Try imports
    try:
        import cv2
    except Exception:
        messagebox.showerror('Missing dependency', 'OpenCV (cv2) is required. Install with:\n\npip install opencv-python')
        return
    try:
        import face_recognition
    except Exception:
        messagebox.showerror('Missing dependency', 'face_recognition is required (this needs dlib). Install with:\n\npip install face_recognition')
        return
    # Pillow is optional but recommended for live camera preview inside Tkinter
    try:
        from PIL import Image, ImageTk
        have_pillow = True
    except Exception:
        have_pillow = False
    try:
        import openpyxl
        have_openpyxl = True
    except Exception:
        have_openpyxl = False

    # load DB and ensure structure
    db = load_db(path)
    ensure_records(db)

    root = tk.Tk()
    root.title('Attendance — Face Register / Mark')
    root.geometry('520x360')

    lbl = tk.Label(root, text='Attendance (Face Recognition)', font=('Segoe UI', 14, 'bold'))
    lbl.pack(pady=8)

    frame = tk.Frame(root)
    frame.pack(pady=6)

    def register_face():
        name = simpledialog.askstring('Register', 'Enter name for this person:')
        if not name:
            return
        # If Pillow is installed, show a live preview and allow the user to capture a frame.
        if have_pillow:
            def on_captured(frame_img):
                # frame_img is a BGR numpy array from OpenCV
                rgb = cv2.cvtColor(frame_img, cv2.COLOR_BGR2RGB)
                encs = face_recognition.face_encodings(rgb)
                if not encs:
                    messagebox.showwarning('No face', 'No face detected. Try again.')
                    return
                encoding = encs[0].tolist()
                sid = add_student(name, path=path)
                db = load_db(path)
                ensure_records(db)
                db['encodings'][sid] = encoding
                save_db(db, path)
                messagebox.showinfo('Registered', f'Registered {name} (id: {sid})')

            camera_preview(on_captured)
        else:
            # fallback: single-shot capture as before, but ask user to install Pillow for nicer UX
            if messagebox.askyesno('Pillow recommended', 'Live preview requires Pillow (pip install pillow).\n\nContinue with single-shot capture?'):
                cap = cv2.VideoCapture(0)
                if not cap.isOpened():
                    messagebox.showerror('Camera error', 'Unable to open camera')
                    return
                ret, frame_img = cap.read()
                cap.release()
                if not ret:
                    messagebox.showerror('Capture failed', 'Could not read frame from camera')
                    return
                rgb = cv2.cvtColor(frame_img, cv2.COLOR_BGR2RGB)
                encs = face_recognition.face_encodings(rgb)
                if not encs:
                    messagebox.showwarning('No face', 'No face detected. Try again.')
                    return
                encoding = encs[0].tolist()
                sid = add_student(name, path=path)
                db = load_db(path)
                ensure_records(db)
                db['encodings'][sid] = encoding
                save_db(db, path)
                messagebox.showinfo('Registered', f'Registered {name} (id: {sid})')

    def recognize_and_mark():
        # show live preview (if possible) so user can position themselves and capture a frame
        def on_captured(frame_img):
            rgb = cv2.cvtColor(frame_img, cv2.COLOR_BGR2RGB)
            encs = face_recognition.face_encodings(rgb)
            if not encs:
                messagebox.showwarning('No face', 'No face detected. Try again.')
                return
            db = load_db(path)
            ensure_records(db)
            known_enc = {sid: [float(x) for x in vals] for sid, vals in db.get('encodings', {}).items()}
            found = False
            import numpy as _np
            for e in encs:
                for sid, kenc_list in known_enc.items():
                    karr = _np.array(kenc_list)
                    matches = face_recognition.compare_faces([karr], e, tolerance=0.5)
                    if matches and matches[0]:
                        name = db['students'].get(sid, {}).get('name', 'Unknown')
                        ts = datetime.datetime.now().isoformat()
                        db.setdefault('records', []).append({'student_id': sid, 'name': name, 'timestamp': ts})
                        date = datetime.date.today().isoformat()
                        db.setdefault('attendance', {}).setdefault(date, {})[sid] = 'present'
                        save_db(db, path)
                        messagebox.showinfo('Marked', f'Marked {name} present at {ts}')
                        found = True
                        break
                if found:
                    break
            if not found:
                messagebox.showwarning('No match', 'Face not recognized. Please register first.')

        if have_pillow:
            camera_preview(on_captured)
        else:
            if messagebox.askyesno('Pillow recommended', 'Live preview requires Pillow (pip install pillow).\n\nContinue with single-shot capture?'):
                cap = cv2.VideoCapture(0)
                if not cap.isOpened():
                    messagebox.showerror('Camera error', 'Unable to open camera')
                    return
                ret, frame_img = cap.read()
                cap.release()
                if not ret:
                    messagebox.showerror('Capture failed', 'Could not read frame from camera')
                    return
                on_captured(frame_img)


    def camera_preview(on_capture_callback):
        """Open a Toplevel with live camera feed and Capture/Cancel buttons.

        on_capture_callback will be called with the captured BGR frame (numpy array).
        """
        win = tk.Toplevel(root)
        win.title('Camera Preview')
        win.geometry('640x520')

        l = tk.Label(win)
        l.pack()

        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            messagebox.showerror('Camera error', 'Unable to open camera')
            win.destroy()
            return

        stop_flag = {'stop': False}

        def _update_frame():
            if stop_flag['stop']:
                return
            ret, frame = cap.read()
            if not ret:
                win.after(100, _update_frame)
                return
            # Convert BGR -> RGB -> PIL -> ImageTk
            img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            im_pil = Image.fromarray(img)
            imgtk = ImageTk.PhotoImage(image=im_pil.resize((600, 420)))
            l.imgtk = imgtk
            l.configure(image=imgtk)
            win.after(30, _update_frame)

        def _on_capture():
            stop_flag['stop'] = True
            ret, frame = cap.read()
            cap.release()
            win.destroy()
            if ret:
                on_capture_callback(frame)

        def _on_cancel():
            stop_flag['stop'] = True
            try:
                cap.release()
            except Exception:
                pass
            win.destroy()

        btnf = tk.Frame(win)
        btnf.pack(pady=6)
        bcap = tk.Button(btnf, text='Capture', command=_on_capture, width=12)
        bcap.grid(row=0, column=0, padx=8)
        bcan = tk.Button(btnf, text='Cancel', command=_on_cancel, width=12)
        bcan.grid(row=0, column=1, padx=8)

        _update_frame()

    def export_records():
        db = load_db(path)
        ensure_records(db)
        records = db.get('records', [])
        if not records:
            messagebox.showinfo('No records', 'No attendance records to export')
            return
        # ask for filename
        out = simpledialog.askstring('Export', 'Enter output Excel filename (e.g. out.xlsx):', initialvalue='attendance.xlsx')
        if not out:
            return
        try:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.title = 'attendance'
            ws.append(['student_id', 'name', 'timestamp'])
            for r in records:
                ws.append([r.get('student_id'), r.get('name'), r.get('timestamp')])
            wb.save(out)
            messagebox.showinfo('Exported', f'Exported {len(records)} records to {out}')
        except Exception as e:
            # fallback to CSV
            try:
                csv_out = os.path.splitext(out)[0] + '.csv'
                with open(csv_out, 'w', newline='', encoding='utf-8') as f:
                    w = csv.writer(f)
                    w.writerow(['student_id', 'name', 'timestamp'])
                    for r in records:
                        w.writerow([r.get('student_id'), r.get('name'), r.get('timestamp')])
                messagebox.showinfo('Exported (CSV)', f'Exported {len(records)} records to {csv_out}')
            except Exception as ex:
                messagebox.showerror('Export failed', f'Failed to export: {ex}')

    btn_reg = tk.Button(frame, text='Register Face', width=18, command=register_face)
    btn_reg.grid(row=0, column=0, padx=8, pady=6)
    btn_mark = tk.Button(frame, text='Recognize & Mark', width=18, command=recognize_and_mark)
    btn_mark.grid(row=0, column=1, padx=8, pady=6)
    btn_export = tk.Button(frame, text='Export to Excel', width=18, command=export_records)
    btn_export.grid(row=1, column=0, padx=8, pady=6)
    btn_list = tk.Button(frame, text='List Registered', width=18, command=lambda: messagebox.showinfo('Registered', '\n'.join([f"{sid}: {s['name']}" for sid,s in load_db(path).get('students',{}).items()]) or 'No students'))
    btn_list.grid(row=1, column=1, padx=8, pady=6)

    note = tk.Label(root, text='Notes: You need face_recognition and OpenCV installed. Install with pip if missing.', font=('Segoe UI',9), fg='#334155')
    note.pack(pady=8)

    root.mainloop()



def parse_args():
    p = argparse.ArgumentParser(prog='attendance.py', description='Simple Attendance Monitoring CLI')
    sub = p.add_subparsers(dest='cmd')

    sub_init = sub.add_parser('init', help='Initialize an empty DB')
    sub_init.add_argument('--path', default=DB_FILENAME)

    sub_add = sub.add_parser('add', help='Add a student')
    sub_add.add_argument('--name', required=True)
    sub_add.add_argument('--id', dest='student_id')
    sub_add.add_argument('--path', default=DB_FILENAME)

    sub_list = sub.add_parser('list', help='List students')
    sub_list.add_argument('--path', default=DB_FILENAME)

    sub_mark = sub.add_parser('mark', help='Mark attendance')
    sub_mark.add_argument('--date', default=datetime.date.today().isoformat())
    sub_mark.add_argument('--id', dest='student_id')
    sub_mark.add_argument('--status', choices=['present','absent','late'], default='present')
    sub_mark.add_argument('--all', dest='all_students', action='store_true')
    sub_mark.add_argument('--path', default=DB_FILENAME)

    sub_report = sub.add_parser('report', help='Report attendance')
    sub_report.add_argument('--date', help='Show attendance for a given date (YYYY-MM-DD)')
    sub_report.add_argument('--id', dest='student_id', help='Show summary for a student id')
    sub_report.add_argument('--path', default=DB_FILENAME)

    sub_export = sub.add_parser('export', help='Export attendance for a date to CSV')
    sub_export.add_argument('--date', required=True)
    sub_export.add_argument('--out', required=True)
    sub_export.add_argument('--path', default=DB_FILENAME)

    sub_gui = sub.add_parser('gui', help='Launch a simple GUI for face registration and attendance')
    sub_gui.add_argument('--path', default=DB_FILENAME)

    return p.parse_args()


def main():
    args = parse_args()
    if args.cmd == 'init':
        init_db(args.path)
    elif args.cmd == 'add':
        add_student(args.name, student_id=args.student_id, path=args.path)
    elif args.cmd == 'list':
        list_students(args.path)
    elif args.cmd == 'mark':
        mark_attendance(args.date, args.student_id, args.status, all_students=args.all_students, path=args.path)
    elif args.cmd == 'report':
        report(args.date, args.student_id, path=args.path)
    elif args.cmd == 'export':
        export_csv(args.date, args.out, path=args.path)
    elif args.cmd == 'gui':
        run_gui(args.path)
    else:
        print('No command given. Use -h for help.')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nInterrupted')
        sys.exit(1)
