# prgauge

How many pull requests did I create, and how many did I review, in the last day,
week, month or year?

It asks two forges:

- GitHub: one GraphQL `contributionsCollection` query covers all four windows
  and returns the PRs you created plus the reviews you submitted.
- GitLab: reads your own events for the year and sorts them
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
- optional: `glab`, logged in, to supply the GitLab host and token when the
  `.env` does not
- Python 3.9 or newer, nothing outside the standard library

## Configuration

Put the settings in a `.env` file. The first one found wins, and inside it only
keys the environment does not already set are used:

1. `$PRGAUGE_ENV`
2. `./.env`
3. `~/.config/prgauge/.env`

| key | meaning |
| --- | --- |
| `GITLAB_URL` | base URL of your GitLab, for example `https://gitlab.example.com` |
| `GITLAB_TOKEN` | the token itself |
| `GITLAB_TOKEN_FILE` | path to a file holding the token, `GITLAB_TOKEN` wins over it |
| `GH_USER` | GitHub login to report on, defaults to the account `gh` is logged in as |
| `GITLAB_USER` | GitLab username to report on, defaults to the token owner |

If `GITLAB_URL` is unset, the default host from `glab config get host` is used,
with the protocol from `glab config get api_protocol` (default `https`). If no
token is set, the token is read from `glab config get token --host <host>`. An
explicit `GITLAB_TOKEN` or `GITLAB_TOKEN_FILE` wins over glab.

GitLab is skipped when neither `.env` nor glab provides a host or a token.
Having only one of host and token is an error and exits 1. Keep the token file
readable by you alone:

```
chmod 600 ~/.config/prgauge/.env
```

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
- Reporting on another account shows only what your credentials may see: GitHub
  hides other people's private contributions, and GitLab returns the events your
  token is allowed to read.
- Looking at someone else's merge requests still skips their own; the exclusion
  follows the account being reported on, not the token owner.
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
