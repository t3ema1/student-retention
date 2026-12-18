# Decision log

Every definition that changes a number, with the options, the choice and the reason.
Figures come from `src/decision_options.py`.

## Settled by the data
| # | Choice | Reason |
|---|---|---|
| S1 | One row = one enrolment (student + course + run) | 3,538 students enrolled more than once, and each attempt can end differently |
| S2 | Add up repeated click rows per student, page and day | The published paper describes daily summaries, but 2,195,960 rows repeat a student-page-day key. Tested in Phase 2: in 68% of repeated pairs the click counts differ, and most repeats are forum and quiz pages, so this does not look like a file loaded twice. No definition below uses click totals |
| S3 | Ignore "banked" submissions when checking activity | 1,909 scores were carried over from an earlier attempt, so they are not new work |
| S4 | An assignment counts as missed 7 days after its deadline | Allows for late work. Changed with `deadline_grace_days` in `dbt/dbt_project.yml` |
| S5 | Early signs are compared only among students who had not withdrawn on the check day | Including students who had already left would make the sign look stronger than it is (58% against 31%, instead of 54% against 29%) |

## Decided (Phase 1)

### D1. Who enters the funnel?
**Choice: students still enrolled after day 0 (29,496; pass rate 52.2%).**
Not chosen: everyone who registered (32,593; 47.2%).
Reason: support during the course cannot reach someone who left before it began. The 3,097 early leavers are reported separately.

### D2. Who counts as dropped out?
**Choice: formal withdrawals, plus failed students with no activity in the final 56+ days (39.5%).**
Not chosen: formal withdrawals only (24.0%).
Reason: the official figure misses about 4 in 10 dropouts. 65% of failed students went silent for 56+ days, against 1.1% of students who passed.
Limit: silent quitting is inferred, not recorded by the university.

### D3. What makes a student "active" at the start?
**Choice: 3+ active days in the first 14 days (67.8% qualify).**
Not chosen: 1+ day in week 1, or 4+ days in the first 4 weeks.
Reason: one login is weak evidence, and by the end of week 4 many students have already left.

## Decided (Phase 2)

### D4. Is "active" a funnel step or a warning sign?
**Choice: a warning sign. It is not a funnel step.**
Not chosen: keeping it as step 2.
Reason: 3,222 of the 15,385 students who passed (21%) were not "active" by D3, so a strict funnel would have removed them and ended at 12,155 passes.
Effect: the funnel now ends at 15,356. The other 29 passes had no newly submitted assignment in the data.
