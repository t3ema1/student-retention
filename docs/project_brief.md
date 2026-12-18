# Project brief

## Question
Where do online students drop out, and who should the support team contact each week?

## Who it is for
A student support manager whose team can only contact a limited number of students each week.

## Data
Open University Learning Analytics Dataset: 32,593 enrolments by 28,785 students in 22 course runs
(2013-2014), with 10,655,280 click records. Licence: CC BY 4.0.
Source: Kuzilek, Hlosta and Zdrahal (2017), https://doi.org/10.1038/sdata.2017.171

## Questions to answer
1. At which step between registering and passing are most students lost?
2. In which weeks do students leave, and does it differ by course and student group?
3. How many students quit without formally withdrawing?
4. Which early signs separate students who leave from students who stay?
5. If the team can contact N students a week, who should they be?
6. How large must an A/B test be to prove that the contact works?

## What this project cannot tell us
- Why a student left. The data records behaviour, not reasons.
- Whether contacting students works. No outreach is recorded, so we design a test instead.
- What happens today, or at other universities. This is one university in 2013-2014.

## Phases
1. Set up, profile the data, agree definitions
2. Load PostgreSQL; build and test the SQL models with dbt
3. Funnel and retention analysis
4. Weekly contact list and A/B test plan
5. Power BI dashboard
6. README, automated checks, publish to GitHub
