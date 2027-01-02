# theater-ctld HTTP API

theater-ctld is the theatre's local status and control daemon, at `http://127.0.0.1:8765` (`THEATER_CTL_PORT`). Its
three pages use this API, and so do other programs on the same computer: [Foyer](https://github.com/praveenchandrahas/foyer)
reads the rig's status, passes its four switches on, and records the level stream during each showing; the mpv panel
reads the status. This page is written from `gui/theater-ctld` and checked against `tests/test_ctld.py` and
`tests/test_ctld_layout.py`.

It speaks HTTP/1.1 with JSON bodies, and **server-sent events** (`text/event-stream`) for the two live streams. It
does not serve WebSocket; its only websocket is its own read-only client to CamillaDSP. The version is in every status
as `ctld.version` (1).

## Rules every request meets

Checked in this order:

| Check | Fails with |
|---|---|
| `Host` is exactly `127.0.0.1:<port>` or `localhost:<port>` (any case). | **421** `{"error": "bad Host header"}` |
| `Origin`, when present, is exactly `http://127.0.0.1:<port>` or `http://localhost:<port>`. | **403** `{"error": "cross-origin request refused"}` |
| *POST only:* the path is one of the eight below. | **404** `{"error": "not found"}` |
| *POST only:* `X-Theater-Token` equals the token (compared in constant time). | **401** `{"error": "token missing or wrong"}` |
| *POST only:* `Content-Length` is at most 4096 bytes (16384 for `/v1/layout/*`). | **413** `{"error": "body too large"}`, and the connection is closed |
| *POST only:* the body is a JSON object (an empty body counts as `{}`). | **400** `{"error": "body must be a JSON object"}` |

An unknown GET path is **404** `{"error": "not found"}`. Every answer carries `Cache-Control: no-store`,
`X-Content-Type-Options: nosniff` and a content-security policy that allows only the daemon's own scripts and no
framing.

**The write token** is a random 43-character string in `$THEATER_STATE_DIR/ctl-token`
(`~/.local/state/theater/ctl-token`), mode 0600, made on first start and kept across restarts (it is made again only
if the file is missing or shorter than 32 characters). The daemon writes it into the three pages in place of
`__TOKEN__`. A program running as the same user reads the file; `theater-ctld --print-token` prints it. GET requests
need no token. See [Safety and security](../user/safety.md#who-can-press-the-buttons) for what the token does and
does not protect against.

### The confirmation handshake

Requests that would make the sound louder, cause a moment of silence, play a test sound, or change the live profile
are answered with **409** and a question the first time:

```json
{"ok": false, "error": "confirm", "message": "a profile switch can cause about 1 second of silence"}
```

Show `message` to the person. If they agree, send **the same request again** with `"confirm": true`. Only the JSON
value `true` counts (`"yes"` or `1` is another 409). Applying a run with the verdict FAIL asks a second question,
`"error": "force"`, answered by sending `"confirm": true, "force": true`. A program must not set `confirm` or `force`
on its own behalf; Foyer passes the question to its page and sends the person's answer back.

## Reading (GET)

| Path | Returns |
|---|---|
| `/`, `/index.html` | The control page (HTML, with the token). |
| `/autocal`, `/autocal.html`; `/layout`, `/layout.html` | The Autocal and Layout pages. 500 if the page files are missing. |
| `/v1/status` | The rig's status (below). |
| `/v1/events` | The status as a stream of events (below). |
| `/v1/levels` | The per-speaker level stream (below). |
| `/v1/autocal` | The runs and what is going on (below). |
| `/v1/autocal/run?id=<run>` | One run's result (below). |
| `/v1/autocal/preview?id=<run>` | What applying a run would change, and whether it can be applied (below). |
| `/v1/layout` | The active layout, the presets and the detected interfaces (below). |

```bash
curl -s http://127.0.0.1:8765/v1/status | python3 -m json.tool
```

### `/v1/status`

Always **200**. The body is what linux-theater-dsp's `eq status --json` prints (its schema is the router's, with
`"schema": 1`), cached for about a second so many clients cost one `eq` run, plus three keys of theater-ctld's own:

| Key | Holds |
|---|---|
| `live` | CamillaDSP's read-only numbers: `{"ok": true, "state", "capture_rate", "buffer_level", "clipped_samples", "load_percent", "capture_peak_db", "playback_peak_db"}` (each `null` if CamillaDSP did not answer it), or `{"ok": false, "reason": "CamillaDSP websocket not reachable (…); add -p 1234 -a 127.0.0.1 to the unit"}`. |
| `underruns_60s` | How many "buffer empty" lines CamillaDSP logged in the last 60 s (read from `journalctl --user -u camilladsp.service` at most every 10 s), **only while something plays**; `null` when idle or unreadable. |
| `ctld` | `{"version": 1}` |

If `eq status --json` fails, the body is `{"error": "…", "live": …, "underruns_60s": …, "ctld": …}` with no router keys.

theater-ctld itself reads these router keys: `eq.switch` (`on`/`off`), `dsp.pmode`, `dsp.flavours.stereo`,
`dsp.flavours.bed`, `dsp.engine.state`, `mpv.playing` and `apps[].patched`. For the rest (the profile, the route, what
plays, the layout's name), see linux-theater-dsp.

### `/v1/events`

A server-sent event stream of the same status: one `data: <status JSON>` event at once, then one whenever the status
changes (ignoring a `time` key), and at least one every 5 s. Checked about once a second. It runs until the client
closes it.

### `/v1/levels`

A server-sent event stream of what CamillaDSP sends to each output, after EQ and bass management: the signal to the
amplifiers, not the sound at the seat. At most **four** streams at once; a fifth gets **429**
`{"error": "too many level streams"}`. Close the stream when you are done; retry a 429 after a few seconds.

The first event describes the channels:

```json
{"layout": ["FL", "FR", "TFL", "TFR", "FC", "LFE", "SL", "SR"], "channels": [{"name": "FL", "role": "bed", "port": 0, "az": -30, "el": 0}, …], "hz": 20}
```

- `layout`: the channel names in CamillaDSP's output order, the order of every level list that follows.
- `channels`: the same channels from the layout file, in the same order, with role, port, azimuth and elevation (for
  drawing); `null` if the layout cannot be loaded.
- `hz`: samples per second (20).

!!! warning "The author's ceiling speakers have two names"
    On the author's 5.1.2 layout, `layout` calls the two ceiling speakers **TFL** and **TFR** (what the page has
    always shown), while `channels`, taken from the layout file, calls them **RL** and **RR**. Match the two lists by
    position, not by name. On every other layout both use the layout file's names.

Then, about 20 times a second:

```json
{"ok": true, "t": 1767366000.123, "peak": [-18.2, -19.0, -60.1, -61.3, -15.4, -22.0, -30.2, -31.0], "rms": […]}
```

`peak` and `rms` are dBFS in `layout` order, rounded to 0.1. Silence is a very large negative number. Either is `null`
when CamillaDSP answers with a different number of channels or no numbers (it is not processing). When CamillaDSP
cannot be reached, an event `{"ok": false, "reason": "CamillaDSP websocket not reachable (…)"}` is sent and it tries
again every 2 s.

### `/v1/autocal`

```json
{"ok": true, "found": true, "runs_dir": "…", "ready": true,
 "runs": [{"id": "20261028-151158", "created": "…", "mode": "five", "simulated": false, "state": "done", "verdict": "FAIL", "message": "…"}],
 "current": {…the newest run's status.json, with "age_s" and "stale"…},
 "trial": {"state": "trial", "run": "…", "remaining_s": 41.5},
 "child": {"alive": true, "preset": "five", "id": "…"},
 "log": ["…last 40 lines of the run started from the page…"]}
```

- `runs`: the newest 30, newest first. Only folders named `YYYYMMDD-HHMMSS` that are real folders (not links)
  directly in the runs folder.
- `current.stale` is `true` when an active run's `status.json` has not changed for 60 s: its process is gone.
- `ready`: the `autocal` package to run was found.
- `trial`: the pending trial of an applied run, read from autocal's `trial.json`, or `null`.
- `child` and `log`: only for a run this daemon started; otherwise `null`.
- With no runs folder: `{"ok": true, "found": false, "runs": [], "current": null, "hint": "no autocal runs folder found; …"}`.

### `/v1/autocal/run?id=<run>`

**404** `{"error": "no such run"}` for an id that is malformed or not a real run folder. A run without a result:
`{"ok": true, "id", "has_results": false, "status"}`. With one: `{"ok": true, "has_results": true, "status", "result"}`,
where `result` has `id`, `created`, `mode`, `simulated`, `target`, `verdict`, `summary`, `warnings`, `table`,
`commands`, `bass` (`rms_to_target_before_db`, `rms_to_target_after_db`) and `heights` (`trim_new_db`,
`rms_to_bed_before_db`, `rms_to_bed_after_db`, `above_5k_matched`). See [formats](formats.md#resultsjson).

### `/v1/autocal/preview?id=<run>`

What the Apply dialog shows: `{"ok": true, "id", "verdict", "summary", "warnings", "simulated", "force_needed",
"changes", "trial", "can_apply", "why_not"}`. `changes` is a list of `{"what": "SR delay", "from": "2.72 ms", "to":
"3.61 ms"}` (delays and trims, the height tone filters and trim, the extra bass filters), from the room the run
started with to its proposal. `can_apply` is `false` with a reason in `why_not` when the run has no proposal, is
simulated, a trial is running, or a run is in progress. A run without a result: `{"ok": true, "can_apply": false,
"why_not": "this run has no result (it did not finish)"}`.

### `/v1/layout`

**503** if the layout module cannot be found. Otherwise: `layout` (the active layout, or `null`), `error` (why the
file was not used, if it was not: *the layout file is invalid (…); showing the built-in 5.1.2*), `path` (with `~`),
`file_exists`, `source`, `plan` (as `channels` above), `upmix` (`{"fits", "kinds", "why"}`), `presets`
(`[{"name", "ports", "channels", "author"}]`), `preset_docs`, `detected` (up to 8 interfaces found in PipeWire:
`{"device", "ports", "suggested"}`) and `limits` (`{"identify_dbfs": -40, "identify_s": 2}`). Each call asks PipeWire
for its output ports.

## Changing things (POST, with the token)

| Path | Body | Does |
|---|---|---|
| `/v1/action` | `action`, `value`, `kind` (flavour), `confirm` | One router switch. |
| `/v1/autocal/start` | `preset`, `confirm` | Start a run. |
| `/v1/autocal/control` | `action` (`continue` or `abort`), `run`, `prompt` | Answer a run's question, or stop it. |
| `/v1/autocal/apply` | `run`, `confirm`, `force` | Apply a finished run with a trial. |
| `/v1/autocal/trial` | `action` (`keep` or `rollback`), `confirm` | Keep or roll back the applied run. |
| `/v1/layout/validate` | `layout` | Check a layout without saving it. |
| `/v1/layout/save` | `layout`, `confirm` | Save the layout file (with a backup). |
| `/v1/layout/identify` | `layout`, `speaker`, `confirm` | A quiet tone on one speaker. |

### `/v1/action`

The fixed table; nothing else can be run:

| `action` | Values | Runs | Asks to confirm while playing |
|---|---|---|---|
| `eq` | `value`: `on`, `off` | `eq on`, `eq off` | `off` only: *EQ off is louder than EQ on* |
| `mode` | `value`: `auto`, `film`, `stereo`, `bed` | `eq mode <value>` | yes: *a profile switch can cause about 1 second of silence* |
| `flavour` | `kind`: `stereo` with `value` `voice`, `balanced`, `wide`; `kind`: `bed` with `value` `subtle`, `balanced`, `wide` | `eq flavour <kind> <value>` | yes, the same |
| `engine` | `value`: `on`, `off` | `eq engine <value>` | yes, the same |

"Playing" means the router's status has `mpv.playing` true, or any `apps[]` entry with `patched`. The answers, in the
order they are decided:

| Status | Body | When |
|---|---|---|
| 503 | `{"ok": false, "error": "…"}` | The router's status could not be read. |
| 400 | `{"ok": false, "error": "mode: value must be one of auto, film, stereo, bed"}` (and so on) | Not in the table. |
| 200 | `{"ok": true, "noop": true, "message": "already set"}` | The value is already set. Checked **before** the confirmation: a no-op never asks. |
| 409 | `{"ok": false, "error": "confirm", "message": "…"}` | Needs confirming and `confirm` is not `true`. |
| 429 | `{"ok": false, "error": "another action is running"}` | Another action held the lock for more than a second. |
| 500 | `{"ok": false, "error": "eq failed: TimeoutExpired"}` | `eq` could not be run, or took over 30 s. |
| 200 or 500 | `{"ok": …, "output": "…"}` | `eq` ran; 200 if it exited 0. `output` is the last 400 characters of what it printed. |

After an action the status cache is dropped, so the next `/v1/status` is fresh. If `notify-send` exists, a desktop
notification names the change.

### `/v1/autocal/start`

`preset` is one of:

| `preset` | Runs | Plays sound, so needs `confirm` |
|---|---|---|
| `check` | `python3 -m autocal check --runs-dir <runs>` | yes |
| `single` | `python3 -m autocal run --runs-dir <runs> --mode single` | yes |
| `five` | `python3 -m autocal run --runs-dir <runs> --mode five` | yes |
| `sim-single` | `python3 -m autocal run --runs-dir <runs> --simulate --mode single` | no |
| `sim-five` | `python3 -m autocal run --runs-dir <runs> --simulate --mode five` | no |

Refused with **400** `{"error": "unknown preset"}`; **409** when autocal is not set up here, when a run is in progress
(started here or in a terminal), when a trial is pending (*press Keep or Roll back first*), or with `"error":
"confirm"` and a message that says what will be played and for how long. The run starts in its own session, in the
autocal checkout, with `AUTOCAL_RUNS_DIR` set and output to `.ctld-run.log` in the runs folder. The daemon waits up to
8 s for the new run folder and answers **200** `{"ok": true, "id": "<run>"}` (`id` is `null` if the folder has not
appeared yet), or **500** `{"error": "autocal exited at once (code N)", "output": "…"}`.

### `/v1/autocal/control`

Writes one empty file in the run's `control/` folder, never following a link and never overwriting: `continue-<prompt>`
or `abort`. The run reads it within a quarter of a second.

- `abort` of a run **this daemon started**, while its process lives: always works. Also sends it SIGINT after 3 s
  and SIGTERM after 8 s if it is still running. **200** `{"ok": true}`.
- Otherwise the run must be active (**409** *this run is not active*), updated in the last 60 s (**409** *it is not
  running any more*), and have a real `control/` folder (**409**).
- `continue` needs the run to be waiting and `prompt` to equal its current question's id (**409** *the run is not
  waiting for you* / *the question changed; look at the page again*). This stops a late click from answering a newer
  question.
- The file already there: **200** `{"ok": true, "noop": true}`. An unknown run: **404**; another `action`: **400**.

### `/v1/autocal/apply`

Checks as `preview` does (**404**, or **409** `{"error": <why_not>}`), then asks: **409** `"confirm"` (*It changes the
live CamillaDSP profile and room settings (a backup is made first) and starts a timed trial*), and for a FAIL run a
second **409** `"force"`. **429** if another autocal action is running. Then runs
`python3 -m autocal apply --runs-dir <runs> <run>` (with `--force` for a FAIL run) with a 120 s limit and answers
**200** `{"ok": <exit 0>, "returncode", "output"}` (the last 4000 characters). autocal's own refusals arrive as
`ok: false` with its message in `output`. Over the limit: **504**.

### `/v1/autocal/trial`

`{"action": "keep"}` runs `autocal keep`. `{"action": "rollback"}` asks first (**409** `"confirm"`, *Restore the
profile that was live before the last apply?*), then runs `autocal rollback`. 60 s limit; the answer is as for apply.

### `/v1/layout/validate`, `/save`, `/identify`

`layout` is a whole layout as a JSON object (the same fields as the [file](../layouts.md#the-layout-file)).

- **validate**: **200** `{"ok": false, "error": "<which field and why>"}` or `{"ok": true, "layout", "plan", "upmix",
  "summary"}`. Changes nothing.
- **save**: **400** if invalid; **409** `"confirm"` (naming the file it writes); **409** while an autocal run or trial is
  in progress; **200** `{"ok": true, "path", "backup", "restart"}`, where `restart` says what to restart. It restarts
  nothing.
- **identify**: `speaker` must be a name in `layout` (**400**). **409** if autocal is not set up here; **409** `"confirm"`; **409** during a run or trial; **429** while
  a tone plays or within a second of the last; then it writes the draft to `$THEATER_STATE_DIR/layout-draft.yml` (0600)
  and runs `python3 -m autocal --layout <draft> identify <speaker>`, 12 s limit. **200** `{"ok": true, "speaker",
  "port", "dbfs": -40, "seconds": 2}`, or **502** with the last line autocal printed.

## Writing a client

From Foyer's `foyer_lib/rig.py`, the pattern that works:

```python
import http.client, json, os

def ask(method, path, body=None, token=None, port=8765):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
    head = {"Host": f"127.0.0.1:{port}"}                 # the daemon answers only to its own name
    if body is not None:
        head["Content-Type"] = "application/json"
    if token:
        head["X-Theater-Token"] = token
    try:
        c.request(method, path, body=None if body is None else json.dumps(body).encode(), headers=head)
        r = c.getresponse()
        return r.status, json.loads(r.read() or b"{}")
    finally:
        c.close()

token = open(os.path.expanduser("~/.local/state/theater/ctl-token")).read().strip()
code, j = ask("POST", "/v1/action", {"action": "mode", "value": "film"}, token)
if code == 409 and j.get("error") == "confirm":
    ...  # show j["message"] to the person; only if they agree, send the same body with "confirm": True
```

- Send no `Origin` header from a program (or send the daemon's own).
- Read the token from the file when you need it, not once at start: the daemon may have made a new one.
- Keep the token out of any page you serve; it is for this user's programs.
- Give `/v1/action` time: the daemon allows `eq` 30 s (Foyer waits 40).
- Poll `/v1/status` at most about once a second (it is cached for a second anyway), or hold one `/v1/events` stream.
- Hold a `/v1/levels` stream only while you need it, and expect **429** when four are open.
- Pass on only the fields of the fixed table; Foyer sends `action`, `value`, `kind` and `confirm` and nothing else.

## autocal-web: a different server

`autocal-web` (`python3 -m autocal.web`, `autocal/web/server.py`) is autocal's own, older page. It is not
theater-ctld and has a different API:

| | |
|---|---|
| Listens on | 127.0.0.1:8765 by default (`--port`, `--bind`): the same port as theater-ctld |
| Token | none |
| Checks | `Host` must be a loopback name (or the `--bind` address) with the port, else **403**; `Origin`, when sent, likewise; a POST with `Sec-Fetch-Site` other than `same-origin` or `none` is **403**; POST needs `Content-Type: application/json` (**415**) and a `Content-Length` (**411**) of at most 4096 bytes (**413**) |
| GET | `/api/runs`, `/api/info`, `/api/action`, `/api/runs/<id>/status`, `/api/runs/<id>/results`; static files from `autocal/web/static/` |
| POST | `/api/runs` `{"mode", "simulate"}` (`mode` is `single` or `five`; simulated unless `simulate` is `false`; **202**), `/api/runs/<id>/continue` `{"prompt_id"}`, `/api/runs/<id>/abort` `{}`, `/api/runs/<id>/apply` `{"confirm": "APPLY"}`, `/api/keep` `{}`, `/api/rollback` `{}` |

It never passes `--force`, so autocal refuses to apply a FAIL run from it.
