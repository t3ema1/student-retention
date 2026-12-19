# A/B test plan: does contacting listed students reduce dropout?

## Why a test is needed
The weekly contact list finds students at risk. It cannot show that contacting them helps, because the data
records no contacts. Only an experiment can answer that.

## The question
Among students who appear on the weekly contact list, does a contact from the support team reduce the share who
drop out?

## Design
| Part | Plan |
|---|---|
| Who takes part | Every student the first time they appear on the weekly list (decisions D5 to D7) |
| How groups are formed | A random 50/50 split, made per student, within each course run |
| Group A | Contacted by the support team within 3 working days of being listed |
| Group B | No extra contact. They keep everything students get today |
| Main result | Dropped out by the end of the course, as defined in decision D2 |
| Supporting results | Submitted the next assignment; active days in the 4 weeks after listing; formal withdrawal |
| Size | 1,561 students per group, 3,122 in total |
| Length | One October intake, with the result about 9 months after the courses start |

- **Why split per student:** some students take two courses at once (193 people were listed in two courses of
  the same intake). Splitting by student keeps each person in one group, so nobody is both contacted and not
  contacted.
- **Why split within each course run:** dropout runs from 19% to 52% between course runs. Splitting inside each
  course run keeps the two groups balanced on course.
- **Why the result takes 9 months:** courses run for 33 to 38 weeks, and silent quitting is only known at the
  end of the course.

## How many students, and why
Without any contact, 49% of listed students drop out. The test is sized to detect a cut to 44%.

| Smallest cut the test can detect | Students needed | Time to collect them |
|---|---|---|
| 10 points (49% to 39%) | 772 | Two course runs |
| **5 points (49% to 44%)** | **3,122** | **One October intake** |
| 3 points (49% to 46%) | 8,698 | A little over a year |
| 2 points (49% to 47%) | 19,588 | Nearly three years |

Settings: two equal groups, 5% significance, 80% power. That means:
- if contacting has no effect, the test will wrongly report one in about 5 of 100 cases
- if contacting cuts dropout by 5 points, the test will detect it in about 80 of 100 cases

A simulation of 10,000 tests at this size confirms both: it detected a true 5-point cut in 80.0% of them, and
reported an effect that was not there in 5.1%.

- **Enough students:** the October 2014 courses listed 4,237 students, so one October intake is enough.
- **How exact the answer will be:** at this size, the 95% confidence interval for the difference is about
  3.5 points either side.
- **If the starting rate differs:** 49% is the average of four intakes, which ranged from 44% to 59%. The
  October intakes were lower, at 47% and 44%. With a starting rate of 44% the test needs 3,046 students, and
  with 54% it needs 3,136, so the plan holds.

Figures come from `src/ab_test_plan.py`.

## How the result will be read
1. Compare the dropout rate of group A and group B, with a 95% confidence interval for the difference.
2. Count every student in the group they were assigned to, even if the contact never reached them. This
   measures what the programme achieves in practice.
3. Read the result once, when all courses in the intake have ended. Looking early and stopping when the numbers
   look good makes a chance result more likely.
4. Decide beforehand what each outcome leads to:

| Result | Action |
|---|---|
| The interval for the cut lies fully above zero | Roll the contact out to all listed students |
| The interval includes zero | No proven effect at this size. Review the contact itself before testing again |
| Dropout is higher in group A | Stop the contact and find out why |

## What could go wrong
| Risk | What to do about it |
|---|---|
| Students in group A tell students in group B | Accept it. It makes the measured effect smaller, not larger |
| Many contacts never reach the student | Report the share reached. The main result still counts everyone assigned |
| The true dropout rate is not 49% | The script shows the size needed for 44% and 54% |
| The list rule or its size changes during the test | Freeze `list_share` and the rule until the intake ends |
| The effect is real but smaller than 5 points | The test will probably miss it. Extending to a second intake is the fallback |

## Is it fair to leave group B out?
Group B loses nothing it has today. The team cannot contact every student at risk, so some students go without a
contact in any case. A random split is the only way to learn whether the contact works, and whether the team's
time is better spent on something else.

## What this plan does not cover
- What the contact says, and whether it is a call, an email or a message. That is the support team's choice.
  It must stay the same for the whole test.
- The cost of a contact. Whether a 5-point cut is worth it depends on that cost.
