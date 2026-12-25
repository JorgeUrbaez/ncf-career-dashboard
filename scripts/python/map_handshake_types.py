"""Map Handshake raw appointment types to Symplicity types.
Input:  data/clean/handshake_appointments_clean.csv
Output: data/clean/handshake_appointments_clean_mapped.csv (new column symplicity_type)
Run from the project root: .venv/Scripts/python.exe scripts/python/map_handshake_types.py
Decisions: 'DROP' rows are removed; blank types become '(no type in Symplicity)'.
"""
import pandas as pd
import os
os.chdir(r"C:\DB4DS\CareerCenter")

MAPPING = {
    'New Student Career Mapping and Strategy with Advisor A - Last Names H-Q (30 minutes)': 'New Student Career Mapping & Planning',
    'New Student Career Mapping and Strategy with Advisor B - Last Names C-Ha (30 minutes)': 'New Student Career Mapping & Planning',
    'New Student Career Mapping and Strategy with Advisor C - Last Names R-Z (30 minutes)': 'New Student Career Mapping & Planning',
    'New Student Career Mapping and Strategy with Sam- Last Names A-B (30 minutes)': 'New Student Career Mapping & Planning',
    'Resume/CV Review (30 minutes)': 'Professional Document Review & Refinement',
    'First-Year/New Transfer Student Career Exploration (30 minutes)': 'New Student Career Mapping & Planning',
    'Fellowships & Scholarships General Information (50 minutes)': 'Explore & Apply: Fellowships & Scholarships',
    'Career Exploration (50 minutes)': 'Explore Careers & AOCs',
    'Career Exploration with Advisor A- Last Names H-Q (50 minutes)': 'Explore Careers & AOCs',
    'Career Exploration with Advisor B - Last Names C-He (50 minutes)': 'Explore Careers & AOCs',
    'Career Exploration with Advisor C - Last Names R-Z (50 minutes)': 'Explore Careers & AOCs',
    'Career Exploration with Sam - Last Names A-B (50 minutes)': 'Explore Careers & AOCs',
    'Career Exploration with Dwayne (50 minutes)': 'Explore Careers & AOCs',
    'Career Exploration with Advisor D (50 minutes)': 'Explore Careers & AOCs',
    'Strategic Career Planning (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Strategic Career Planning with Advisor B - Last Names C-Ha (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Strategic Career Planning with Advisor C - Last Names R-Z (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Strategic Career Planning with Advisor A - Last Names H-Q (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Strategic Career Planning with Sam - Last Names A-B (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Strategic Career Planning with Dwayne (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Strategic Career Planning with Advisor D (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Fourth-Year Check-In (20 minutes)': 'Post-Grad Planning',
    'Fourth-Year Check-In with Advisor B - Last Names C-Ha (20 minutes)': 'Post-Grad Planning',
    'Fourth-Year Check-In with Advisor A - Last Names H-Q (20 minutes)': 'Post-Grad Planning',
    'Fourth-Year Check-In with Advisor C - Last Names R-Z (20 minutes)': 'Post-Grad Planning',
    'Fourth-Year Check-In with Sam - Last Names A-B (20 minutes)': 'Post-Grad Planning',
    'Fourth-Year Check-In with Advisor E - Last Names S-Z (20 minutes)': 'Post-Grad Planning',
    'Fourth-Year Check-In with Dwayne (20 minutes)': 'Post-Grad Planning',
    'Fourth-Year Check-In with Advisor D (20 minutes)': 'Post-Grad Planning',
    'Fourth-Year Check-In with Lisandra - Last Names Ci-J (20 minutes)': 'Post-Grad Planning',
    'Fellowships & Scholarships Applications Writing, Editing, or Review (90 minutes)': 'Explore & Apply: Fellowships & Scholarships',
    'Graduate/Professional School General Information (50 minutes)': 'Post-Grad Planning',
    'Graduate/Professional School General Information with Advisor A - Last Names H-Q (50 minutes)': 'Post-Grad Planning',
    'Graduate/Professional School General Information with Advisor B - Last Names C-Ha (50 minutes)': 'Post-Grad Planning',
    'Graduate/Professional School General Information with Sam - Last Names A-B (50 minutes)': 'Post-Grad Planning',
    'Graduate/Professional School General Information with Advisor C - Last Names R-Z (50 minutes)': 'Post-Grad Planning',
    'Graduate/Professional School General Information with Dwayne (50 minutes)': 'Post-Grad Planning',
    'Graduate/Professional School General Information with Advisor D (50 minutes)': 'Post-Grad Planning',
    'Full-time Job Search Strategy (50 minutes)': 'Post-Grad Planning',
    'Full-Time Job Search Strategy with Advisor B - Last Names C-Ha (50 minutes)': 'Post-Grad Planning',
    'Full-Time Job Search Strategy with Advisor A- Last Names H-Q (50 minutes)': 'Post-Grad Planning',
    'Full-Time Job Search Strategy with Sam - Last Names A-B (50 minutes)': 'Post-Grad Planning',
    'Full-Time Job Search Strategy with Advisor C - Last Names R-Z (50 minutes)': 'Post-Grad Planning',
    'Full-Time Job Search Strategy with Advisor D (50 minutes)': 'Post-Grad Planning',
    'Full-Time Job Search Strategy with Dwayne (50 minutes)': 'Post-Grad Planning',
    'Resume/CV Review & Refinement with Advisor A- Last Names H-Q (50 minutes)': 'Professional Document Review & Refinement',
    'Resume/CV Review & Refinement with Advisor B - Last Names C-Ha (50 minutes)': 'Professional Document Review & Refinement',
    'Resume/CV Review & Refinement with Sam - Last Names A-B (50 minutes)': 'Professional Document Review & Refinement',
    'Resume/CV Review & Refinement with Advisor C - Last Names R-Z (50 minutes)': 'Professional Document Review & Refinement',
    'Resume Writing for Beginners (50 mins)': 'Professional Document Writing for Beginners',
    'Internship Searching (50 minutes)': 'Internship Searching 101',
    'Internship Searching with Dwayne (50 minutes)': 'Internship Searching 101',
    'Internship Searching with Advisor D (50 minutes)': 'Internship Searching 101',
    'Internship Application Strategies with Advisor A - Last Names H-Q (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Internship Application Strategies with Advisor B - Last Names C-Ha (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Internship Application Strategies with Sam - Last Names A-B (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Internship Application Strategies with Advisor C - Last Names R-Z (50 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Personal Statement Writing (Graduate & Professional School)': 'Post-Grad Planning',
    'Internships General Info (30 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Cover Letter Writing for Beginners': 'Professional Document Writing for Beginners',
    'Mock Interview for Class Assignment (50 minutes)': 'Mock Interview Practice',
    'Bacc Exam Practice (30 minutes)': 'Prepare for Thesis & Bacc Exam Practice',
    'Global Education/Study Abroad Application Process': 'Explore & Apply: International Education/Study Abroad/National Student Exchange',
    '(blank)': '(no type in Symplicity)',
    'Mock Interview/Interview Prep (50 minutes)': 'Interview Preparation Tips & Tricks',
    'Pre-Health Advising (50 minutes)': 'Pre-Health Career Planning & Strategies for Success',
    'Networking Tips, Tricks & Communication Strategies': 'Networking Tips & Tricks and Elevator Pitch/Introduction Practice',
    'Mock Interview Practice with Advisor A - Last Names H- Q (50 minutes)': 'Mock Interview Practice',
    'Mock Interview Practice with Sam - Last Names A-B (50 minutes)': 'Mock Interview Practice',
    'Mock Interview Practice with Advisor B - Last Names C-Ha (50 minutes)': 'Mock Interview Practice',
    'Mock Interview Practice with Advisor C- Last Names R-Z (50 minutes)': 'Mock Interview Practice',
    'Mock Interview Practice with Dwayne (50 minutes)': 'Mock Interview Practice',
    'Interview Preparation Tips & Tricks (30 minutes)': 'Interview Preparation Tips & Tricks',
    'Part-Time Jobs with Student Career Assistant (30 minutes)': 'Develop Your Job and/or Internship Search Strategy',
    'Student Research Travel Grant (SRTG) General Info or Application Help (30 minutes)': 'Student Research Travel Grant (SRTG) Application Strategy & Review',
    'Mock Interview for Fellowships or Scholarships (50 minutes)': 'Explore & Apply: Fellowships & Scholarships',
    'Job/Internship/Grad School Offer Evaluation & Salary Negotiation (50 minutes)': 'Offer Evaluation & Salary Negotiation',
    'Internships': 'Develop Your Job and/or Internship Search Strategy',
    'Change/Explore AOCs (50 Minutes)': 'Explore Careers & AOCs',
    'Change/Explore AOCs with Advisor B - Last Names C-Ha (50 minutes)': 'Explore Careers & AOCs',
    'Change/Explore AOCs with Advisor A- Last Names He-Q (50 minutes)': 'Explore Careers & AOCs',
    'Change/Explore AOCs with Advisor C - Last Names R-Z (50 minutes)': 'Explore Careers & AOCs',
    'Change/Explore AOCs with Sam - Last Names A-B (50 minutes)': 'Explore Careers & AOCs',
    'Change/Explore AOCs with Dwayne (50 minutes)': 'Explore Careers & AOCs',
    'Global Education/Study Abroad Exploration': 'Explore & Apply: International Education/Study Abroad/National Student Exchange',
    'Focus 2 Career Assessment Review (50 minutes)': 'New Student Career Mapping & Planning',
    'Personal Statement Writing for Graduate & Professional School with Sam - Last Names A-B (50 minutes)': 'Post-Grad Planning',
    'Personal Statement Writing for Graduate & Professional School with Advisor B - Last Names C-Ha (50 minutes)': 'Post-Grad Planning',
    'Personal Statement Writing for Graduate & Professional School with Advisor A- Last Names H-Q (50 minutes)': 'Post-Grad Planning',
    'Personal Statement Writing for Graduate & Professional School with Dwayne (50 minutes)': 'Post-Grad Planning',
    'Personal Statement Writing for Graduate & Professional School with Advisor C - Last Names S-Z (50 minutes)': 'Post-Grad Planning',
    'Personal Statement Writing for Graduate & Professional School with Advisor D (50 minutes)': 'Post-Grad Planning',
    'Career Planning': 'Explore Careers & AOCs',
    'Internship Searching 101': 'Internship Searching 101',
    'Career Exploration with a Student Career Assistant (30 minutes)': 'Internship Searching 101',
    'Resume/CV Writing or Review with Advisor D (50 minutes)': 'Professional Document Review & Refinement',
    'Resume/CV Writing or Review with Dwayne (50 minutes)': 'Professional Document Review & Refinement',
    'Resume/CV Writing or Review with Lisandra - Last Names Ci-J (50 minutes)': 'Professional Document Review & Refinement',
    'Mock Interview/Interview Prep for Graduate School (50 minutes)': 'Post-Grad Planning',
    'Pre-Law Advising (45 minutes)': 'Post-Grad Planning',
    'Cover Letter Writing (30 minutes)': 'Professional Document Writing for Beginners',
    'Mock Interview Session': 'Mock Interview Practice',
    'Internships For-Credit Paperwork': "Something Else? Let's Talk!",
    'Entrepreneurship': "Something Else? Let's Talk!",
    'Career Mentor Session (Peer-to-Peer)': 'Career Connections: Mentorship, ProNet & Networking',
    'Elevator Pitch/Introduction Practice (30 minutes)': 'Networking Tips & Tricks and Elevator Pitch/Introduction Practice',
    'Peer to Peer Consult (30 mins)': 'DROP',
    'Front Desk Question': "Something Else? Let's Talk!",
}

df = pd.read_csv("data/clean/handshake_appointments_clean.csv", dtype=str)
n0 = len(df)
df["symplicity_type"] = df["appointment_type"].map(MAPPING)
df.loc[df["appointment_type"].isna(), "symplicity_type"] = "(no type in Symplicity)"

unmapped = df["symplicity_type"].isna().sum()
dropped = (df["symplicity_type"] == "DROP").sum()
print("rows in:", n0, "| unmapped:", unmapped, "| dropped:", dropped)
assert unmapped == 0, "some raw types are not in MAPPING"

out = df[df["symplicity_type"] != "DROP"]
print("rows out:", len(out))
print(out["symplicity_type"].value_counts().to_string())
out.to_csv("data/clean/handshake_appointments_clean_mapped.csv", index=False)
