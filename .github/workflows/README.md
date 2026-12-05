# Triggering the live desk from outside GitHub's scheduler

The two live jobs are time-critical: `live-bids` must finish inside 03:15 to 04:50 ET on the day
before the operating day, and `live-results` runs inside 11:00 to 14:00 ET. GitHub's `schedule`
event is best effort. In the desk's first week it dropped every slot inside the bid window and
fired this repository's crons about once a day, hours late. The crons stay, at odd minutes and
every twenty minutes, but the jobs can also be started by any scheduler that can send one HTTPS
request a day. Both jobs are idempotent: a run outside its window, or one that finds the day's
sheet or results already written, exits in a few seconds and commits nothing, so a second trigger
is harmless.

## 1. A token that can only start these workflows

GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate
new token.

| Field | Value |
|---|---|
| Token name | `nyiso-desk-dispatch` |
| Expiration | 90 days (write the renewal date into your calendar; GitHub also emails a week before) |
| Resource owner | your account |
| Repository access | Only select repositories → `nyiso-virtual-desk` |
| Repository permissions | Actions: Read and write (Metadata: Read-only is added automatically) |

Nothing else. The token can start and read workflow runs in this one repository and can do
nothing anywhere else. Copy it once; GitHub does not show it again. It never goes into the
repository, an issue, or a note.

## 2. Test it once from a terminal

Type the token at the prompt so it stays out of the shell history, then dispatch a dry run:

```bash
read -s GH_DISPATCH_TOKEN
```

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer $GH_DISPATCH_TOKEN" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  https://api.github.com/repos/nishantneupane/nyiso-virtual-desk/actions/workflows/live-bids.yml/dispatches \
  -d '{"ref":"main","inputs":{"dry_run":"true","trigger":"outside-cron"}}'
```

`204` means GitHub accepted it. Within a minute the run appears:

```bash
gh run list --repo nishantneupane/nyiso-virtual-desk --workflow live-bids --limit 1
```

Outside the window the job exits with status `skip`; inside it, `dry_run` builds the sheet and
commits nothing. Either way the trigger path is proven. Inputs are strings in the API, so
`"true"`, not `true`.

## 3. The schedule

Any service that can send a POST with custom headers on a schedule in the `America/New_York`
time zone will do; cron-job.org's free tier does, and Cloudflare Workers' cron triggers do with a
few lines of code. Create four jobs, all with the same method, headers and body shape:

| Job | Time (America/New_York) | URL ends with | Body |
|---|---|---|---|
| bids | 03:20 daily | `/actions/workflows/live-bids.yml/dispatches` | `{"ref":"main","inputs":{"trigger":"outside-cron"}}` |
| bids retry | 04:05 daily | same | same |
| results | 11:20 daily | `/actions/workflows/live-results.yml/dispatches` | `{"ref":"main","inputs":{"trigger":"outside-cron"}}` |
| results retry | 12:40 daily | same | same |

Method `POST`. Headers:

```text
Accept: application/vnd.github+json
Authorization: Bearer <the token>
X-GitHub-Api-Version: 2022-11-28
Content-Type: application/json
```

The URL prefix is `https://api.github.com/repos/nishantneupane/nyiso-virtual-desk`. GitHub answers
`204 No Content`; tell the service that any 2xx is success and to notify you on anything else.
The retry slots exist for the morning the first request fails or the runner is slow; when the
first run already wrote the sheet, the second exits with `skip`.

The `trigger` input is what makes these runs count. The dashboard's clean-day streak counts a run
no hand started: GitHub's own `schedule` event, or a dispatch that passes `trigger=outside-cron`.
A dispatch from the Actions page by hand leaves the input empty, is recorded as
`workflow_dispatch`, and does not count.

## 4. What stays on GitHub's side

The crons in `live-bids.yml` (`17,37,57 7,8,9 * * *`) and `live-results.yml` (`30 15,16,17 * * *`)
stay. If GitHub fires one inside its window first, the outside trigger's run skips; if GitHub is
late again, the outside trigger carries the day. Both jobs share the `live-desk` concurrency
group, so two triggers close together queue rather than run at once. `live/runs.csv` records
every run with its trigger, and the dashboard shows which path produced each day's sheet.

## 5. If the scheduling service is down

A hand dispatch from the Actions tab inside the window still writes the sheet, and the
`force` input writes one outside the window. Both are recorded as `workflow_dispatch` and break
the clean-day streak, which is the point: the record says how each day's sheet came to exist.
