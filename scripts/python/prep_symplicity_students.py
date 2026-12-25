"""Clean the Symplicity API student file for loading.
Input:  data/symplicity/students.csv   (from symplicity_pull.py)
Output: data/clean/symplicity_students_clean.csv (what gets imported into stg_student)
Run from the project root: .venv/Scripts/python.exe scripts/python/prep_symplicity_students.py
Rules (same decisions as the old cleaned file):
  - drop 4 staff accounts (surnames set in STAFF_SURNAMES_REGEX)
  - drop test accounts: no N-number, N-number not in N######## form, or test-looking names
  - blank class_level / degree_level / status -> 'Unknown'
  - is_alumnus = alum flag OR class_level 'Alumni'
  - major = full text from the API ('Economics; Liberal Arts' stays as one value)
Prints counts only, never rows.
"""
import ast, os
import pandas as pd
os.chdir(r"C:\DB4DS\CareerCenter")

d = pd.read_csv("data/symplicity/students.csv", dtype=str)
n0 = len(d)

staff = d.last_name.str.fullmatch(os.environ.get("STAFF_SURNAMES_REGEX", r"(?!)"), case=False, na=False)
bad_n = d.n_number.isna() | ~d.n_number.fillna("").str.fullmatch(r"N\d{8}")
testname = d.last_name.str.contains(r"^001|SympTester|001Test", case=False, na=False) | \
           d.email.str.contains(r"@test\.edu$|^ven_symplicity@", case=False, na=False)
print("staff", staff.sum(), "| test (no/odd N-number)", bad_n.sum(), "| test (name/email)", testname.sum())
d = d[~(staff | bad_n | testname)].copy()

def label(v):
    if pd.isna(v): return None
    x = ast.literal_eval(v)
    return x.get("label") or x.get("id")

out = pd.DataFrame({
    "symplicity_id": d.symplicity_id,
    "n_number": d.n_number,
    "first_name": d.first_name,
    "last_name": d.last_name,
    "student_email": d.email.str.strip().str.lower(),
    "major_name": d.majors.fillna(""),
    "class_level": d.class_level.fillna("Unknown"),
    "degree_level": d.degree_level.fillna("Unknown"),
    "status": d.status.fillna("Unknown"),
    "is_alumnus": ((d.alum == "True") | (d.class_level == "Alumni")).map({True: "true", False: "false"}),
    "graduation_date": d.graduation_date.fillna(""),
    "gender": d.gender.map(label),
})
dups = out.student_email.duplicated().sum() + out.n_number.duplicated().sum()
print("rows in", n0, "-> out", len(out), "| duplicate email/N-number:", dups)
out.to_csv("data/clean/symplicity_students_clean.csv", index=False)
