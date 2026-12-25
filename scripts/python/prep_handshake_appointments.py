"""
Handshake appointments: xlsx -> one clean CSV for staging.

Why this exists: the 8 yearly sheets do not share one layout. In 2021, 2022
and part of 2020 an unnamed "Where" column sits before Status, so every value
from Status onward is one column to the right of its header. 2023+ names that
column. This script finds the layout per row (is the status word in the
Status column or the next one?) and writes the same 15 columns for every row.

Input : the Handshake "Appointment Data Pull 2018-2025.xlsx"
Output: data\\handshake_appointments_clean.csv  (FERPA: names, emails; never commit)
Usage : python scripts\\python\\prep_handshake_appointments.py "<path to xlsx>"
Needs : openpyxl. Free-text Description is NOT copied (it can hold notes).
"""
import csv
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import openpyxl

OUT = Path(__file__).resolve().parent.parent.parent / "data" / "clean" / "handshake_appointments_clean.csv"
STATUSES = {"completed", "cancelled", "no_show", "approved", "started"}
MEDIUMS = {"In Person", "Online (Zoom or Google Meets)", "Virtual on Handshake",
           "Phone Call", "Email", "InterviewStream Mock Interview"}
COLUMNS = ["appointment_id", "handshake_student_id", "student_email", "student_name",
           "staff", "appointment_type", "appt_when", "status", "checked_in",
           "meeting_format", "walk_in", "school_year", "education_level",
           "graduation_date", "source_sheet"]


def txt(v):
    v = None if v is None else str(v).strip()
    return v or None


def flag(v):
    return "true" if v is True else "false" if v is False else None


def iso(v):
    return v.strftime("%Y-%m-%d %H:%M:%S") if isinstance(v, datetime) else None


def main(path):
    wb = openpyxl.load_workbook(path, read_only=True)
    n_out, shifted, odd_medium, bad_when = 0, 0, Counter(), 0
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for ws in wb.worksheets:
            rows = ws.iter_rows(values_only=True)
            hdr = list(next(rows))
            idx = {h: i for i, h in enumerate(hdr) if h is not None}
            s = idx["Status"]
            for r in rows:
                r = list(r) + [None] * (len(hdr) + 2)
                if r[idx["Appointment ID"]] is None:
                    continue          # blank rows the sheet pads with
                # layout: status word in the Status column, or one to the right
                off = 0 if r[s] in STATUSES else 1 if r[s + 1] in STATUSES else 0
                shifted += off
                at = lambda k: r[s + k + off]   # k: 0 Status, 1 Checked In, 2 Description,
                #                                  3 Medium, 4 Walk In, 5 School, 6 College,
                #                                  7 School Year, 8 Majors, 9 Minors,
                #                                  10 Education Level, 11 Graduation Date
                medium = txt(at(3))
                if medium not in MEDIUMS:
                    odd_medium[medium is not None] += 1
                    medium = None
                if iso(r[idx["When"]]) is None:
                    bad_when += 1
                w.writerow([
                    txt(r[idx["Appointment ID"]]), txt(r[idx["Student ID"]]),
                    (txt(r[idx["Student Email"]]) or "").lower() or None,
                    txt(r[idx["Student Name"]]), txt(r[idx["Staff"]]),
                    txt(r[idx["Appointment Type"]]), iso(r[idx["When"]]),
                    txt(at(0)), flag(at(1)), medium, flag(at(4)),
                    txt(at(7)), txt(at(10)),
                    (at(11).strftime("%Y-%m-%d") if isinstance(at(11), datetime) else None),
                    ws.title,
                ])
                n_out += 1
    print(f"rows written: {n_out}  (layout-shifted rows: {shifted}; "
          f"rows with no usable date: {bad_when}; "
          f"medium blanked: {odd_medium.get(True, 0)} unrecognized, {odd_medium.get(False, 0)} empty)")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main(sys.argv[1])
