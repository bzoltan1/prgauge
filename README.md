# prgauge

How many pull requests did I create, and how many did I review, in the last day,
week, month or year?

It asks two forges:

- GitHub: one GraphQL `contributionsCollection` query covers all four windows
  and returns the PRs you created plus the reviews you submitted.
- GitLab (gitlab.suse.de): reads your own events for the year and sorts them
  into the four windows. A review there is a merge request by someone else that
  you commented on (thread, diff or discussion note), approved or closed.

## Example

```
$ prgauge
PRs created and reviewed as of 2026-12-31T08:50:34Z

forge     window       created  reviewed
GitHub    day                5        10
GitHub    week              13        66
GitHub    month             20        70
GitHub    year             224       142
GitLab    day                0         0
GitLab    week               0         0
GitLab    month              0         2
GitLab    year              25         6

TOTAL     day                5        10
TOTAL     week              13        66
TOTAL     month             20        72
TOTAL     year             249       148
```

The table goes to stdout and the explanation goes to stderr, so
`prgauge | your-parser` only sees numbers.

## Requirements

- `gh`, logged in (`gh auth login`)
- Python 3.9 or newer, nothing outside the standard library
- A GitLab token, either in `GITLAB_TOKEN` or as plain text in the file named by
  `TOKEN_FILE` at the top of the script
- `GH_USER` if the GitHub login in the script is not the one you want

## How it counts

- Windows are rolling: 1, 7, 30 and 365 days back from now, not
  calendar-aligned.
- GitHub counts submitted reviews: approve, request changes, or a review whose
  verdict is only a comment. A plain comment in the PR thread does not count,
  because the search API cannot filter those by date. GitHub has no
  self-review, so there is nothing to skip.
- GitLab counts distinct merge requests per window, so ten comments on one MR
  count once. Your own MRs are skipped: answering a reviewer on your own MR, or
  closing your own superseded one, is not a review. Pushes, issues and wiki
  edits are ignored.

## Caveats

- The GitLab docs say the user-events endpoint does not return merge request
  events. It does. If that ever changes, the tool says so on stderr instead of
  printing zeros.
- When a configured forge fails you get its real error on stderr, the other
  forge's rows, and exit code 1. A forge you did not configure is not a
  failure.
- GitHub caps a `contributionsCollection` at one year, which is why the year
  window is 365 days.
- The GitLab half takes about 10 seconds: the events come in pages, and every
  reviewed merge request needs an author lookup.

## Tests

```
python3 -m unittest discover -s tests
```

## Install

```
install -Dm755 prgauge ~/.local/bin/prgauge
```

## License

MIT
