# Test cases

Each folder in `cases/` is one small pull request.

- `before/` and `after/` hold the files that change. The patch is worked out from them.
- `case.json` holds the rest:

| Field | Meaning |
| --- | --- |
| `title`, `body` | What the reviewer sees. Don't hint at the problem |
| `guide`, `discussion` | Optional REVIEW.md text and earlier comments |
| `source` | Where the case comes from. The reviewer never sees it |
| `problem` | The one known problem, with its file, lines in `after/` and one or two sentences. `null` for a clean case |
| `fair` | Optional, for clean cases: places where a comment is reasonable and is not a false alarm |
| `approved` | `true` once a person has read the case and agrees with it |

Changing a case makes its saved results out of date. Approving it does not.

Code from other projects keeps its license in the case folder.
