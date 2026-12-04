# Task: Build a School Schedule Management Dashboard in Django

Build a complete admin-facing **School Schedule Management Dashboard** using Django. Work in the current VS Code workspace. Build incrementally in the priority order below, run `python manage.py check` and the tests after each phase, and don't move on while anything is broken.

## Stack
- Python 3.12+, Django 5.x, SQLite (dev)
- Django templates + vanilla JS (no React). Optional: HTMX for inline interactions.
- Plain CSS with CSS variables (no Tailwind build step). Chart.js via CDN only for dashboard charts.
- Django auth for login; admin-only access via `LoginRequiredMixin` + `UserPassesTestMixin`.
- Use the `messages` framework for toasts.

## Project setup
- Project: `schoolsched`. Apps: `accounts`, `core` (dashboard/shared), `schedules`, `people` (instructors, students), `enrollment`, `tasks`.
- `requirements.txt`, `.env` for SECRET_KEY/DEBUG, `README.md` with setup steps.
- `templates/base.html` (sidebar + topbar), `templates/partials/` (toast, confirm modal, pagination, form field, empty state), `static/css/`, `static/js/`.
- A `seed_data` management command with realistic sample data (about 8 instructors, 40 students including irregular ones, 15 schedules, a few intentional conflicts, 10 tasks).

## Data models
- **Instructor**: employee_id (unique), first/last name, email (unique), contact, department
- **Course**: code (unique), name, units
- **Student**: student_id (unique), name, email, program, year_level, section, status (active/inactive), `is_irregular` bool
- **Schedule**: course FK, section, days (multi-select: Mon–Sun), start_time, end_time, room, instructor FK, academic_year, semester, status (active/cancelled/draft). Validate that end > start.
- **Enrollment**: student FK, schedule FK, date_enrolled. `UniqueConstraint(student, schedule)` to block duplicate enrollment. Also block enrolling in a second schedule of the same course for the same term.
- **Task**: title, description, due_datetime, schedule FK (class/subject), instructor FK, status (pending/in_progress/done/overdue)
- **Submission**: task FK, student FK, submitted_at, status. Unique (task, student).

## Business rules (put these in `services.py`, not in views)
1. **Conflict detection**: a schedule conflicts if it shares a day AND overlapping time range with another active schedule for the same **instructor** or the same **room** in the same academic year/semester. Return which resource conflicts and with what. Enforce it in `Schedule.clean()` and show it as a warning state on the form.
2. **Student schedule overlap**: warn and block when enrolling a student into a schedule that overlaps one of their existing enrollments.
3. **Irregular students**: can be enrolled in schedules across different year levels and sections. Show a personalized weekly schedule for them.
4. **Task visibility**: a student only sees tasks for schedules they're currently enrolled in. Enforce this in the queryset (`Task.objects.visible_to(student)`), not only in templates.
5. Deleting a schedule, student, instructor or task requires a confirmation step. Use `PROTECT` or warn when deletion would cascade-delete enrollments.

## Navigation (left sidebar, collapsible on mobile)
Dashboard, Schedule Management, Instructors, Students, Enrollment, Irregular Students, Assignments/Tasks, Reports, Settings. Use inline SVG icons next to each item, with an active-state highlight.

## Design system (extend the existing identity, don't replace it)
Define everything as CSS variables in `static/css/tokens.css`:
- Dark theme, near-black background (e.g. `#0b0f0e`), card surface slightly lighter.
- **Mint/spring-green** primary accent for interactive elements (buttons, nav, "Today"), success and confirm.
- **Muted gray-green** for structural gridlines.
- A third distinct tone or outline style for **class badges**, so structure, interaction and data are visually separate.
- **Destructive red** for delete and errors, **amber** for warnings. Neither should compete with the mint accent or the yellow logo.
- Yellow lightning-bolt logo in a rounded black square as the brand mark.
- All color pairs must meet WCAG AA contrast. Rounded corners, minimal borders, clear type hierarchy, consistent spacing.
- Reusable component classes: `.btn`, `.btn-danger`, `.card`, `.table`, `.badge`, `.pill`, `.form-field`, `.toast`, `.modal`.

## Screens (each as class-based views + templates)
**Login**: full-bleed empty-classroom background image, centered translucent card, pill-shaped inputs, and the logo.

**Schedule grid (refine, highest priority)**
- Weekly grid with days as columns and time slots as rows. Class badges are rounded pills in their slot. All 7 columns have equal width (`grid-template-columns: repeat(7, 1fr)` with `table-layout: fixed`).
- Top bar: view tabs ("Main View" / "Today") on the left, prev/next date arrows in the center, an "Assignments" pill with a pending-count badge on the right.
- Show the date range (e.g. "Sep 6–12, 2026") next to the "Today" button, driven by a `?week=YYYY-MM-DD` query param.
- Arrow buttons are at least 44×44px, with `:hover`, `:active` and `:focus-visible` states and `aria-label="Previous week"` / `"Next week"`.
- Highlight today's column. Add a thin current-time line across today's column (small JS, updates every minute).
- Always show time labels on the left edge, even when the grid is empty, in 24-hour format or explicit AM/PM.
- Empty cells show a faint "+" on hover/focus and link to the Add Schedule form, prefilled with day and time.
- Tap/hover on a badge reveals instructor and room (tooltip or popover that is also keyboard-accessible).

**1. Admin Dashboard**: summary cards (total students, instructors, schedules, enrolled students, irregular students), upcoming classes list, recent-activity feed (a simple `ActivityLog` model written by signals), and 1–2 Chart.js charts only where useful.

**2. Schedule Management**: table with search, filters (day, instructor, room, semester, status), sortable columns and pagination (10/page). Add/Edit `ModelForm` with all fields, inline validation, and an amber conflict warning that names the clashing schedule.

**3. Instructors**: list with search/filter, detail page (contact, department, assigned subjects, weekly schedule), Add/Edit form.

**4. Students & Enrollment**: student list with search/filter, profile page (program, year, section, status, enrolled subjects), enrollment flow to add/remove a student from a class, with duplicate and overlap errors.

**5. Irregular Students**: toggle regular/irregular, build a custom subject list across year levels/sections, assign available schedules, block duplicates, and show a personalized schedule grid.

**6. Assignments/Tasks**: list and board view (grouped by status), Add/Edit form, submission-tracking view, and the student-visibility rule above.

**Reports and Settings**: simple pages (enrollment per schedule, instructor load, CSV export). Settings holds the academic year/semester defaults.

## Interaction and system states
- Confirmation modal (accessible, focus-trapped) before every delete.
- Success, error and warning toasts via `messages`, auto-dismissing and keyboard accessible.
- Loading state on submit buttons (disable and show a spinner) and in any async fragment.
- Inline field errors on every form, with `aria-describedby`.
- Pagination on every long table.
- Custom 403/404 pages in the same theme.

## Responsive
- Desktop: sidebar always visible. Tablet: collapsed icon rail. Mobile: off-canvas sidebar with a hamburger button.
- Tables collapse into stacked cards below ~640px (use `data-label` attributes) or scroll horizontally inside a wrapper. The weekly grid scrolls horizontally on mobile with sticky time labels.

## Accessibility
Semantic HTML, visible focus rings, labels on all inputs, `aria-current` on active nav, `aria-live` on toasts, and no information conveyed by color alone (add icons or text to the status badges).

## Build order (stop and verify after each)
1. Project scaffold, auth, base layout, design tokens
2. Schedule grid usability fixes
3. Schedule CRUD with conflict detection
4. Instructors
5. Students and enrollment
6. Irregular students
7. Tasks and submissions
8. Dashboard and reports
9. Responsive pass, validation and error-state pass

## Quality bar
- Write tests for the conflict detection, duplicate enrollment, overlap, and task-visibility rules.
- Use `select_related`/`prefetch_related` to avoid N+1 queries on list pages.
- Keep views thin and put logic in `services.py` or model methods.
- Finish with a README section listing how to run migrations, seed data and tests, plus the demo admin login.

Start with phase 1. Before writing code, briefly outline the folder structure and models, then proceed.


