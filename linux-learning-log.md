# Linux coaching — current handoff

Updated: 2026-12-06. The learner replaced the quiz format with one practical exercise at a time. The current agreement is in `AGENTS.md`.

## Evidence so far

- `diagnostic-01`: 7/10. Basic commands, package tooling and initial service checks are familiar. Redirection and applying owner/group permission needed work. LVM was explicitly unfamiliar.
- `gallery-02`: 7/10. Correct on reading group permission and the owner precedence example; this is conceptual evidence, not proof of running Linux tasks. Errors remained on `/srv` placement and redirection order (`2>&1` before `>`). The learner marked weakness on stderr, ACL and the combined permission scenario.
- The learner has not yet demonstrated user/group creation, an actual ACL check, or a non-root deployment in the practical format. Do not infer completion.

## Current request and teaching method

One concrete task, short Tips, then a text box: what they ran, what worked or failed, and whether it was engaging. Keep technical terms in English. Keep the HTML short. No quiz batches or decorative story. Prioritize job skills for Sysadmin/DevOps, using LPIC-1/2 as a coverage map.

## Curriculum update — 2026-12-06

The learner requested the full LPIC-1/2 exercise bank, search, completion filters, priority sorting and a 90-day plan at 20 minutes/day. `lpic-coach/curriculum.py` now contains 90 practical sessions mapped to all 83 active top-level objectives in the checked official LPIC-1 v5.0 / LPIC-2 v4.5 lists. Objective 104.4 is removed and excluded. Mapping is not proof of mastering every bullet. Setup/download/build waiting time is separate; 30 hours is an intensive first pass, not guaranteed exam readiness.

All sessions are open for browsing, one task shown at a time. Filters cover LPIC level, topic, status and priority; sort by day or importance. `done` is the learner's completion claim, while `verified` requires evidence-based coach review. The next suggested session is the earliest unfinished one. This explicit request replaces the former navigation lock behind coach review.

The learner subsequently requested separate pages to reduce clutter: `/catalog.html` is the search/filter/progress page; `/exercise.html?exercise=lab-...` is the focused exercise page. Search/filter preferences persist between visits; the exercise page keeps the existing draft and timer storage keys. Existing root exercise links still work.

## Earlier practical exercise

`practice-01-permissions`: create isolated lab users/groups and a file; set owner/group, allow `lab_dev` read/write and `lab_ops` read using ACL, change owner to `lab_app`, then verify access using `sudo -u`. No commands have been run on the learner's behalf.

## Next action for the coach

Read `lpic-coach/practice-progress.json` after the learner submits. Review actual output, save a short report using `practice.review_attempt`, and give one diagnostic action or recommend the next appropriate session. User/group work is split across days 7–10; non-root Docker transfer is day 39. Legacy exercise IDs remain supported. The UI can record completion and feedback but must not auto-certify competence.

Old quiz responses and reports remain in `course-progress.json` and `reports/`. They are history, not an instruction to resume quizzes.
