# AI pull request reviewer, with evals

Claude reviews my pull requests. This repo holds that reviewer, and a test that has to pass before I can change it.

A prompt edit can look better and still make a reviewer miss more bugs. So every change to the prompt, the model or the script runs on a set of small pull requests with known problems. The change is blocked if the reviewer catches clearly fewer of them, or raises more false alarms.

**Status:** the gate is on. In each of three baseline runs, the reviewer caught 11 of 12 known problems and raised a false alarm on 1 of 4 clean cases. The problem it misses is a SQL injection that an earlier comment claims was already checked. The 16 cases were picked from 40 after one run of all 40, where it caught 29 of 30 problems and commented on 2 of 10 clean cases. The cases that were cut are in the history of [pull request 3](https://github.com/Adam-Tidball/ai-pr-reviewer/pull/3).

## How it works

1. **Cases.** Most have one known problem: a real bug from my own work, a real bug from an open source project, or one written for this set. The rest are clean, to catch false alarms. [How a case is written](evals/CASES.md)
2. **Review.** Each case goes through the same code and prompt as a live pull request.
3. **Grading.** A problem counts as caught when a comment is within 5 lines of it and a second model agrees that it describes the same problem. Any comment on a clean case is a false alarm, unless a person has marked it as fair.
4. **Gate.** A new version is compared with a baseline that has three runs of every case. If its first run catches at least 10 percentage points fewer problems, or comments on two more of the 4 clean cases, it runs again and the average decides.

A run that fails, for example on a usage limit, is reported as an error and tried again. It never counts as a missed problem.

## What it can't tell you

- With 12 problems, the gate catches large drops and misses small ones. In a simulation with guessed catch rates, it blocked about 3 in 4 changes that lost 20 percentage points, and about 1 in 30 that lost nothing.
- Most kinds of problem have one case, so losing a whole kind can look like one unlucky miss.
- The cases are small and mostly TypeScript, Python and GitHub Actions. The scores don't say how the reviewer does on other code.
- Claude helped write cases, and Claude models do both the reviewing and the grading. A person approves every case before it counts.
- Saved results are files in this repo, so the gate stops mistakes, not someone who edits them.

## Keeping it cheap

- Each case has to test something the others don't.
- Evals run only when someone adds the `eval` label to a pull request.
- Results are saved for each version of the reviewer and of each case, so nothing is paid for twice.
- The gate and the tests only read files. They never call Claude.
- Every run adds its cost, and how many percentage points of the plan's limits it used, to [usage.json](evals/results/usage.json). Anything else using the plan at the same time is counted too.

## Running it

It needs Python 3.12 or later. There is nothing to install for the tests.

```sh
python3 -m unittest discover -s tests -t .   # tests, no Claude
python3 -m evals.gate                        # the gate, no Claude
python3 -m evals.run --runs 1                # one run of every case, uses Claude
```

To run evals on GitHub, save a token from `claude setup-token` as an Actions secret named `CLAUDE_CODE_OAUTH_TOKEN`.

## Using the reviewer in another repo

Add the same secret there, then add this workflow. Use a full commit hash from this repo in place of `COMMIT`.

```yaml
name: Review

on:
  pull_request:
    types: [opened, reopened, ready_for_review, labeled]

permissions: {}

jobs:
  review:
    if: >-
      !github.event.pull_request.draft &&
      github.event.pull_request.head.repo.full_name == github.repository &&
      (github.event.action != 'labeled' || github.event.label.name == 'review')
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: read
      pull-requests: read
    outputs:
      review: ${{ steps.review.outputs.review }}
    steps:
      - id: review
        uses: Adam-Tidball/ai-pr-reviewer/review@COMMIT
        with:
          claude_token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}

  post:
    needs: review
    if: needs.review.outputs.review != ''
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      pull-requests: write
    steps:
      - uses: Adam-Tidball/ai-pr-reviewer/post@COMMIT
        with:
          review: ${{ needs.review.outputs.review }}
```

Keep the two jobs apart. Claude reads text that anyone can write, so it has no tools, the job that holds its token can't write to GitHub, and the job that posts never sees the token. An optional `REVIEW.md` tells the reviewer what matters in that repo.
