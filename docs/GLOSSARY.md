# Glossary

**Total**
The number of records in a period, such as appointments held. One student can add many.

**Unduplicated**
The number of distinct students in a period. A student seen five times counts once.

**Engagement**
One student attending one CEO appointment, workshop or event. A workshop with 20 students is 20 engagements. Only attendance counts: cancelled, no-show and registered-only rows are kept on record but are not engagements.

**Event type**
What kind of engagement it was: Counseling, Workshop, Information Session, Event, Career Fair or Lobby Check-In. Counseling is split further by the counseling type in the report (e.g. "Resume review").

**Cancelled appointment**
An appointment that was booked and then cancelled. It is kept on record but not counted as an engagement.

**Walk-in**
An appointment a student attended without booking.

**Month**
The calendar month of an engagement's date. Reports are filtered by month.

**Academic year and term**
Groupings of months into a school year and its terms. The academic year runs July 1 to June 30 (AY2025 = July 2024 to June 2025). Not stored; worked out from dates when a report needs them, by date only: July 1 starts a new year.

**Reach**
Any Center activity that is not an individual appointment: presentations, events, classroom visits, workshops, Careers in Weeks programming.

**Alumnus**
A student flagged as an alumnus in Symplicity, or whose class level is "Alumni".

**Staff-only account**
A CEO or campus staff member who has a student account in Symplicity. Not a student, and not loaded as one.

**Staging**
A temporary holding table for a downloaded Symplicity report, checked and moved into the real tables, then deleted.

**Rejected row**
A Symplicity report row whose student cannot be matched to a known student. It is not loaded, and it is reported to the user, never silently skipped.

**Backfilled alumnus**
A past student found in a Handshake file but not in the student list. Added as an alumnus so their history is kept, and listed in the load output, never silently added.

**Coverage gap**
A stretch of days or months with no rows from either system (for example around the Handshake to Symplicity changeover). It means missing data, not a quiet period, and is never shown as zero.
