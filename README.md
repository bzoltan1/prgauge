# pr-activity

How many pull requests did I create, and how many did I review, over the last
day / week / month / year?

Queries two forges:

- **GitHub** — one GraphQL `contributionsCollection` query with four windows
  (created PRs, submitted reviews) via `gh`.
- **GitLab** (gitlab.suse.de) — paginates your own events for the last year and
  buckets them; reviews are distinct merge requests you commented on,
  approved, closed or declined.

## Example

```
$ pr-activity
PR activity, rolling windows ending 2026-12-31T08:40:21Z

forge     window       created  reviewed
GitHub    last day           5        10
GitHub    last week         13        66
GitHub    last month        20        70
GitHub    last year        224       142
GitLab    last day           0         0
GitLab    last week          0         0
GitLab    last month         0         3
GitLab    last year         25        17

TOTAL     last day           5        10
TOTAL     last week         13        66
TOTAL     last month        20        73
TOTAL     last year        249       159
```

## Requirements

- `gh` (authenticated: `gh auth login`)
- Python 3.9+ (stdlib only)
- GitLab token: `GITLAB_TOKEN` in the environment, or a file at
  `~/.config/opencode/secrets/gitlab_suse_de.token`
- `GH_USER` (default `bzoltan1`) selects the GitHub account.

A forge that cannot be queried prints a warning on stderr; the other one still
reports.

## Semantics and caveats

- Windows are **rolling** (1, 7, 30, 365 days back from now), not
  calendar-aligned.
- **GitHub** counts *submitted reviews* — approve, request changes, or a
  comment-verdict review. Plain comments in a PR's conversation thread are not
  counted, because GitHub's search API cannot filter them by date.
- **GitLab** counts distinct merge requests per window, so ten comments on one
  MR count once. Events are filtered to merge requests; pushes, issue work and
  wiki edits are ignored.
- GitHub's `contributionsCollection` caps a window at one year, which is why
  "last year" is 365 days.

## Install

```
install -Dm755 pr-activity ~/.local/bin/pr-activity
```

## License

MIT
