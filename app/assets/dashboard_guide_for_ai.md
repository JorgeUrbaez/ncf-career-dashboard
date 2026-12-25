# NCF Career Center Dashboard: guide for AI assistants

> **How to use this file:** upload or paste it into Claude, ChatGPT or any other AI chat, then ask
> where to find something, e.g. *"Where do I see how many walk-ins we had last year?"* or
> *"How do I download the monthly numbers for the Annual Report?"*

## Instructions for the assistant

You are helping a staff member of the New College of Florida (NCF) Career Center use their
dashboard. This file describes every page, number, chart, control and download in it.

- Answer with **where to click**: the page name, the section heading on that page, and which
  controls to set. Quote names exactly as they appear below (they match the screen).
- **Do not invent or estimate numbers.** This file has no figures on purpose: the data updates
  every morning. Tell the person where the number is shown instead.
- If something is not in the dashboard (see "What the dashboard does not have"), say so plainly
  and say where it might come from instead.
- Keep answers short and step-by-step. The people asking are not technical.
- Definitions matter (an "appointment" is not a "student"). Use the ones in "Words used".

## The basics

- **Address:** https://ncf-career-center.streamlit.app (public; no sign-in needed to view).
- **If it says the app is asleep:** click the button to wake it and wait about a minute.
- **Data is current through yesterday.** It refreshes automatically every morning at about
  4 AM Eastern from Symplicity. The exact "data through" date is on the **About the data** page.
- **Menu (top bar):** **Our story** (home), **Our numbers** (the detailed pages), **Update data**
  (staff only), **How to**.
- **Jump anywhere:** press **/** or **Ctrl+K** and type a page name, or click **Jump to...**
  (bottom right).
- **Your choices follow you:** the year, comparison year and interval level picked on one page
  stay the same on the other pages.

## Words used

- **Academic year (AY):** July 1 to June 30. "2025-26" means July 2025 to June 2026. Some charts
  label years by the year they end in (2026 = 2025-26).
- **Year in progress:** the current academic year. It is only partly over, so it is drawn
  **hatched** (striped) or in gold, and it is often compared "over the same dates" as last year.
- **Appointments:** every completed one-on-one appointment. **Cancelled ones are not counted.**
  Future bookings count only once their date has passed.
- **Students served:** each student counted **once** in the period shown, however many times they came.
- **Visits per student:** appointments divided by students.
- **Came back / repeat:** a student with **two or more** appointments in the same academic year.
- **Came once / one-time:** exactly one appointment that year.
- **Walk-in:** a drop-in appointment that was not booked ahead.
- **Meeting format:** in person, online, or phone/email/other.
- **Reason / appointment type:** the type chosen when the appointment was booked (e.g. resume
  review, mock interview). Types were grouped together with Center staff. "Type not recorded"
  means the source system had no type.
- **Class year:** First year, Second year, Third year, Fourth year+, Graduate, Alumni,
  Other / unknown. It is each student's **current** level, so older years are approximate.
- **Gray whiskers / interval:** the range a share or average could move from year to year by
  chance. Level set by **Interval level** (80%, 90%, 95%). Plain counts have no whiskers.
- **q value:** a p-value adjusted for testing many groups at once (Benjamini-Hochberg). A group
  "differs" when q is below the threshold shown.

## Downloads (on every detailed page)

- Under almost every chart: **Download chart (PNG)** (high resolution, for slides and reports)
  and **Download data (CSV)** (exactly the numbers drawn in that chart, opens in Excel).
- Under tables: **Download table (CSV)**.
- **See the numbers** boxes (click to open) show the table behind a chart.
- On the home page, the dot picture has **Save this picture** and **Download counts**.
- Hovering over any bar, line or cell shows its exact value.

---

## Page: Our story (home page)

A scrolling story for a general audience. Numbers update daily.

1. **Dot picture** (top): one dot per appointment since 2018-19, shaped like the NCF shield.
   Buttons: **All of them**, **Year by year** (dots stacked into one column per academic year,
   with counts), **Walk-ins** (booked ahead vs walked in), **Coming back** (first visit that year
   vs coming back). Text beside it says what each view shows.
2. **Strip of four numbers** under the picture: appointments since July 1 (and the % change vs
   the same dates last year), students who came last full year, appointments last full year,
   and the share of those students who came back.
3. **Story slides** (scroll down; once past the opening, links at the top jump to Students,
   Coming back, Reasons, Busy months and This year):
   - **01 Showing up:** students served last full year, with a small bar chart by year.
   - **02 Every conversation:** appointments last full year, with a bar chart by year.
   - **03 Coming back:** % of students who came back, by year.
   - **04 The open door:** % of appointments that were walk-ins.
   - **05 What brings them:** the top reasons. Keep scrolling: one card per reason
     ("Reason 01 of 06" ...) with its appointment count, share of the year and a short description.
   - **06 The rhythm of the year:** the busiest month.
4. **Race chart** ("Every year, same starting line"): one line per academic year, counting
   appointments from July 1. Shows whether this year is ahead of or behind past years on the same
   date. Buttons: **Pause/Play**, **Restart**, speed (**1x** etc.). Below it: **Download chart
   (PNG)** and **Download data (CSV)**.
5. **07 And this year?:** the expected finish for the year in progress (see Looking ahead).
6. A closing takeaway, with links to the detailed pages.

## Page: Our numbers

A menu of questions. Each row opens a detailed page and shows a headline figure:
At a glance, Students served, Who they are, Why they come, When they come, Coming back,
Walk-ins and format, Looking ahead, About the data.

**Every detailed page starts with the same control box:**
- **Year**: the academic year to look at.
- **Compare with**: a second year, or "No comparison".
- **Interval level**: 80%, 90% or 95% confidence (width of the gray whiskers).
- **How to read this page**: the picked year is drawn in the main color, the compared year in
  the second color, other years in gray.

Then a one-sentence takeaway in a highlighted box, then the cards and charts below.

## Page: At a glance (`/glance`)

- **Four cards:** **Students served**, **Appointments**, **Students who came back** (or **Visits
  per student** when comparing the year in progress), **Walk-in appointments** (%). Each card
  shows the change vs the compared year and a small trend line.
- If the year in progress is compared with last year, both are counted from **July 1 to the same
  date**, so it is a fair match (a note says so).
- **Year by year:** bar chart of every academic year. Pick the measure above it: **Students
  served**, **Appointments**, **Students who came back (%)**, **Walk-in appointments (%)**.
- **Side by side** (only when a comparison year is picked): table of the two years with the change
  and a statistical test for each measure.
- **Keep exploring:** links to the other pages.

## Page: Students served (`/served`)

- **Cards:** Students served, Appointments, Visits per student.
- **Year by year:** bars for **Students (each counted once)**, **Appointments** or **Visits per student**.
- **Growth from one year to the next:** % change from the year before, for the measure picked above.
  (2019-20 is short because of the spring 2020 shutdown, so its change and the next one are unusual.)
- **Fair comparison: ... so far:** this year vs the same dates last year, for Students,
  Appointments and Walk-ins.
- **See the numbers:** table by year with Students, Appointments, Visits per student, Came once,
  Came back.
- **Distribution of visits per student, by year:** mean, median, 90th percentile, maximum.

## Page: Who they are (`/who`)

- **Cards:** the three largest class years and their share of students.
- **The mix, group by group:** students per class year; switch between **Number of students**
  and **Share of students (%)**.
- **Did the mix change?** (with a comparison year): table of each class year's change in share,
  with test results.
- **How the mix has changed:** stacked bars, each year adds to 100%.
- **Follow one group:** pick a **Class year** to see its share every year.
- **See the numbers:** students by class year and academic year.

## Page: Why they come (`/why`)

- Controls: **How many reasons to show** (slider, 4 to 15) and **Count**: **Appointments** or
  **Share of the year (%)**.
- **Top reasons in [year]:** horizontal bars per appointment type (and the compared year).
- **Biggest changes** (with a comparison year): the reasons that grew or shrank most, in
  percentage points; full color and * = a real difference after adjustment.
- **All appointment types: change, interval, p and q:** the full comparison table.
- **Follow reasons over time:** pick **Reasons** to draw each one's share of the year as a line.
- **All appointment types for this year:** every type with appointments, students and share.

## Page: When they come (`/when`)

- Controls: **Count**: **Appointments** or **Students**; **Add other years to the lines**.
- **[Appointments/Students] by month:** one line per year, July to June, with a wide gray band
  for the average year.
- **Every year at a glance:** heat map, rows = years, columns = months, darker = busier.
- **Which weekday, which month:** heat map of average appointments per open day by weekday and
  month; a note names the busiest slot.
- **Typical month:** average of full years per month, with your picked year drawn over it.
- **Seasonality table:** mean, spread, min, max, share of the year and seasonal index per month.

## Page: Coming back (`/back`)

- **Cards:** **Came back** (%), **Came once** (%), **Visits per student**.
- **Share who came back:** bars by year (the year in progress looks lower: less time to return).
- **How many times students visit:** share of students with 1, 2, 3, 4 to 5, and 6 or more visits.
- **Every year:** the same bands stacked for every year.
- **Average visits per student:** bars by year.

## Page: Walk-ins and format (`/access`)

- **Cards:** **Walk-ins** (% of appointments), **In person** (%), **Online** (%).
- **Walk-in share of appointments:** bars by year.
- **Meeting format:** share of appointments by format.
- **Walk-in rate within each format:** of the appointments held each way, how many were drop-ins.
- **Format over the years:** stacked bars, each year adds to 100%.
- Note: the two source systems recorded walk-ins and format differently, so compare years
  across the July 2025 switch with care.

## Page: Looking ahead (`/ahead`)

- Controls: **Rest of the year compared with the usual pace** (slider, -30% to +30%, to test a
  busier or quieter rest of the year) and **Interval level** (80/90/95%).
- **Takeaway:** where the year in progress should finish, with a prediction range.
- **Cards:** expected finish for **Appointments** and **Students served**, and **So far**.
- **Method** note and **Download back-test (CSV)** (how well the method would have predicted past years).
- **Against past years:** full-year appointments by year, with this year's expected finish and range.
- **Running total through the year:** cumulative appointments by month; the **dashed** line is the estimate.

## Page: About the data (`/about`)

- **What you are looking at**, **Words used** (definitions), and the **data through** date.
- **Inside the database:** a diagram of the database tables (hover a card to see how it connects).
- **Where the data comes from:** Handshake (2018 to July 31, 2025) and Symplicity (August 1, 2025
  onward). They do not overlap, so nothing is counted twice.
- **Things to keep in mind:** the limits listed below.

## Page: Update data (`/update`)

Staff only, with a personal sign-in. Pulls the latest appointments from Symplicity. Usually not
needed: the same update runs automatically every morning.

## Page: How to

Instructions for running and maintaining the dashboard, and a handover section.

---

## Quick answers: "where do I find ...?"

| Question | Where |
|---|---|
| How many students did we see this year / last year? | **At a glance** card *Students served* (pick the **Year**); or **Students served** |
| How many appointments? | **At a glance** card *Appointments*; **Students served** → *Year by year* |
| Are we ahead of or behind last year? | Home page **race chart**; **At a glance** with the year in progress compared with last year (same dates) |
| Numbers for the Annual Report (one year) | **At a glance** with that **Year**; download any chart's **CSV** |
| Year-over-year growth | **Students served** → *Growth from one year to the next* |
| Which class years use the Center? | **Who they are** |
| Did first years use us more than last year? | **Who they are**, pick a **Compare with** year → *Did the mix change?* |
| Most common appointment reasons | **Why they come** → *Top reasons*; home page cards *05 What brings them* |
| Did mock interviews (or any type) go up? | **Why they come** → *Follow reasons over time*, pick the type |
| Busiest month / quietest month | **When they come** (takeaway box and *by month* chart) |
| Busiest weekday | **When they come** → *Which weekday, which month* |
| Planning staffing by season | **When they come** → *Typical month* and *Seasonality table* |
| How many students came back / repeat visitors | **Coming back** |
| How many walk-ins | **Walk-ins and format** card *Walk-ins*; home dot picture → **Walk-ins** |
| In person vs online | **Walk-ins and format** → *Meeting format* |
| Where will this year end up? | **Looking ahead** (also home slide *07 And this year?*) |
| A chart for a slide deck | Any chart → **Download chart (PNG)** |
| The data behind a chart, in Excel | Any chart → **Download data (CSV)**; or **See the numbers** |
| How current is the data? | **About the data** ("Data runs through ...") |
| Where does the data come from? | **About the data** → *Where the data comes from* |

## What the dashboard does not have

- **Workshops, information sessions, events, career fairs and lobby check-ins**: not loaded yet.
  All pages cover **one-on-one appointments only**.
- **Names, emails or student IDs**: never shown, by design (student privacy law, FERPA). Only counts.
- **Post-graduation outcomes (First Destination Survey), internships, employers, job postings**: not included.
- **Majors** are in the database but have no page yet.
- **A custom date range** (e.g. one semester): not available; pages work by academic year, and the
  *by month* charts and CSVs on **When they come** can be added up by hand for a term.
- **Class year in past years** is approximate (it is each student's current level).
- **2018-19** starts in October 2018, so it is a short year. **2019-20** is affected by the
  spring 2020 shutdown.

## If something looks wrong

- Numbers changed since yesterday: expected, the data updates every morning.
- The app is asleep or slow to open: click the wake-up button and wait about a minute.
- A number seems off: check the **Year** and **Compare with** boxes at the top of the page
  (they carry over from the last page you visited), and whether the year is still in progress.
- Anything else: contact whoever maintains the dashboard (see the **How to** page).
