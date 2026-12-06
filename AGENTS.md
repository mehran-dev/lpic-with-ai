# Linux coaching — current agreement

The learner wants practical Linux readiness for Sysadmin and DevOps work. LPIC-1/2 objectives guide coverage; exam scores are not the product.

## Teaching format

- Keep the catalog and exercises on separate pages. `/catalog.html` contains search, filters, progress and the curriculum map. `/exercise.html?exercise=...` shows one task, Tips, timer and result form, with a link back to the catalog. No multiple-choice quizzes, ten-question batches, or long introductions. Preserve filters and per-exercise drafts when navigating between pages.
- Write concise Persian prose. Keep technical terms in English: user, group, owner, permission, ACL, shell, stdout, Dockerfile, non-root, etc. Do not translate them into Persian equivalents.
- Use a concrete job task with an observable end state: create a file/user/group, change owner, verify permission, then apply the same concept in a deployment.
- Keep HTML focused: task, a few collapsed Tips, one text area for commands/output/results/questions and feedback. Ask whether it worked and whether it was engaging, without a separate questionnaire.
- Tips should show useful commands for discovery, changes, and verification. Explain a command only as much as needed for this task.
- Let the learner run commands. Do not create host users, change host permissions, install packages, or run Docker just to complete their exercise for them.
- Use clearly named lab resources and a disposable VM for system administration exercises. Never modify real project secrets or production resources as teaching setup.

## Coaching loop

1. Read the latest submitted attempt and its exact output before choosing the next exercise.
2. Separate self-report from demonstrated skill. "Done" is not proof; no keyword-based grading of free text.
3. Give short, specific feedback and save an evidence-based report for the exercise. Identify what worked, the next blocker, and one next action.
4. If stuck, give one useful diagnostic step and let them retry the same exercise. Preserve all attempts.
5. All 90 exercises are browseable by explicit user request. Recommend prerequisites and the next unfinished day; do not lock navigation behind coach review. A user-marked `done` is separate from coach-verified skill.
6. Take feedback every exercise and adapt. The learner explicitly rejected dry exam/interview language and decorative stories.
7. Fast progress means fewer irrelevant explanations, useful repetition, and transfer to real work. Do not claim job readiness or LPIC mastery from quiz scores.

## Current application and records

- App: `lpic-coach/`; start with `python3 lpic-coach/server.py` (localhost:8766) or `sh start.sh`.
- Curriculum: `curriculum.py`, 90 sessions of 20 minutes active time; days 1–40 LPIC-1, 41–90 LPIC-2 including review. `objectives.json` records 83 active objectives from LPIC-1 v5.0 and LPIC-2 v4.5 (checked 2026-12-06); removed objective 104.4 is excluded. Each active objective has at least one mapped session, not a claim that every subskill has been independently demonstrated.
- Progress and attempts: `practice-progress.json`; per-exercise reports: `reports/lab-*.json`. Legacy practical exercise IDs and quiz data remain readable.
- Search and filters: level, topic, status, priority, plus sorting by day or practical importance. Priority is coach-assigned job relevance, not official LPI exam weight. A 20-minute timer is optional; setup, download and long builds can take extra time.
- Do not guarantee mastery of both certifications in 30 hours. Keep the 90-day plan usable and record unfinished sessions honestly; provide targeted extra practice when evidence calls for it.
- After reading a practical submission, use `practice.review_attempt(exercise_id, attempt_id, summary, next_action, decision)` to save the evidence-based report. `decision` is `retry` or `completed`; only review of the latest attempt can mark the skill verified. Keep the report concise and cite the submitted command/output.
- Previous quiz records in `course-progress.json` are historical evidence only. Keep them intact; do not make the learner repeat them.
- `linux-learning-log.md` is the current coaching handoff. Old assessment prose is historical, not the current curriculum.
