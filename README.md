# prgauge

How many pull requests did I create, and how many did I review, over the last
day / week / month / year?

Queries two forges:

- **GitHub** — one GraphQL `contributionsCollection` query with four windows
  (created PRs, submitted reviews) via `gh`.
- **GitLab** (gitlab.suse.de) — paginates your own events for the year and
  buckets them. "Reviewed" means distinct merge requests **by other people**
  that you commented on (including diff and discussion notes), approved or
  closed.

## Example

```
$ prgauge
PR activity, rolling windows ending 2026-12-31T08:50:34Z

forge     window       created  reviewed
GitHub    day           5        10
GitHub    week         13        66
GitHub    month        20        70
GitHub    year        224       142
GitLab    day           0         0
GitLab    week          0         0
GitLab    month         0         2
GitLab    year         25         6

TOTAL     day           5        10
TOTAL     week         13        66
TOTAL     month        20        72
TOTAL     year        249       148
```

The table goes to stdout; the notes below it go to stderr, so
`prgauge | your-parser` sees only the numbers.

## Requirements

- `gh` (authenticated: `gh auth login`)
- Python 3.9+ (stdlib only)
- GitLab token: `GITLAB_TOKEN` in the environment, or a plain-text token file
  at the path named by `TOKEN_FILE` at the top of the script.
- `GH_USER` (optional) selects the GitHub account; it defaults to the login
  set in the script.

## Behaviour and caveats

- Windows are **rolling** (1, 7, 30, 365 days back from now), not
  calendar-aligned.
- **GitHub** counts *submitted reviews* — approve, request changes, or a
  comment-verdict review. Plain comments in a PR's conversation thread are not
  counted, because GitHub's search API cannot filter them by date, and
  self-reviews are not a thing on GitHub.
- **GitLab** counts distinct merge requests per window, so ten comments on one
  MR count once. Your own merge requests are excluded: answering a reviewer on
  your MR is not a review, and neither is closing your own superseded MR.
  Pushes, issues and wiki edits are ignored.
- The GitLab API documentation currently claims the user-events endpoint does
  not return merge request events, while in practice it does. If that changes,
  the tool reports no merge request events on stderr rather than silently
  printing zeros.
- If a configured forge fails, its real error goes to stderr, the other forge
  is still reported, and the exit code is 1. A forge that is not configured is
  not an error.
- GitHub's `contributionsCollection` caps a window at one year, which is why
  "year" is 365 days.
- The GitLab path takes ~10 s: paginated events plus one author lookup per
  reviewed merge request.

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
