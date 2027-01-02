# Safety and security

Two different questions: what stops Roomtone from playing something that hurts ears or speakers, and who can press
its buttons.

## The sound

### Limits inside autocal

These live in autocal's code. Neither the Autocal page nor any option can change them.

| Limit | Value |
|---|---|
| Peak of every generated test signal | **-20 dBFS**. A signal over it is refused before it is played (`REFUSED (level cap)`). |
| Level ramp | Starts at -50 dBFS, rises in 6 dB steps, stops as soon as the microphone hears it clearly. |
| Sweeps | 12 dB above the ramp's stop, never over -20 dBFS, and lower if the microphone's peak would pass -10 dBFS. |
| Frequency ranges | Height speakers from 100 Hz, other speakers from 40 Hz, the sub 35 to 200 Hz (`--lfe-from` 25 to 60). 12 dB quieter below 35 Hz. |
| Kind of signal | Only sweeps, short chirps and short bursts: no steady tones. |
| Live monitor (every 50 ms) | Stops playback on a clipped microphone sample, a microphone peak over -6 dBFS, the abort file, or sub distortion: a second harmonic over -20 dBc for 0.6 s, or over -6 dBc at once. Playback stops within 250 ms of the cause. |
| Identify tone (Layout page, `autocal identify`) | At most -40 dBFS, 2 s, one speaker, with fades. |

-20 dBFS is a limit on the signal, not on the sound in the room: that depends on your amplifier's volume, which
Roomtone cannot see. Start low.

The test kits under `tools/` and `scripts/tone-test.sh` do **not** have these limits: they play what their generators
make, and `tone-test.sh` plays a steady sine until you stop it.

### Before anything changes

- autocal **never applies anything by itself**. `apply` is a separate command, or a button that shows what will
  change and asks.
- `apply` makes a backup first, and starts a trial (60 s by default) that puts the backup back unless you `keep` it.
  If CamillaDSP fails to restart, the backup goes back at once. `rollback` works at any time.
- A FAIL run needs `--force`, or a second, separate confirmation on the page. A simulated run is never applied.
- The control page and the mpv panel ask before a switch that makes the sound louder (EQ off) or can cause a second of
  silence (mode, flavour, engine) while a film plays.
- The Autocal page asks before anything that plays sound, says what will be played, and allows one run at a time, none
  during a trial. The Layout page asks before saving and before each tone.

## Who can press the buttons

theater-ctld is reachable from this computer only. What protects it:

| Measure | Against |
|---|---|
| It listens on **127.0.0.1** only. There is no option to listen on the network. | Other computers. |
| Every request must name it in its `Host` header as `127.0.0.1:<port>` or `localhost:<port>`, else **421**. | DNS rebinding: a web page reaching it through a name it controls. |
| A request with an `Origin` header from anywhere else is refused, **403**, even with the token. | Other web sites, through your browser. |
| Every `POST` needs the **write token** in `X-Theater-Token`, else **401**. | Pages and programs that have not read the token. |
| Actions come from a **fixed table**, run as a list of arguments, never through a shell. The only free parts are checked: a run id must look like `YYYYMMDD-HHMMSS` and be a real folder (not a link) directly in the runs folder; a question id is short letters and digits. | Anything being run that was not meant to be. |
| Bodies are capped at 4 KB (16 KB for the Layout page), pages carry a content-security policy that allows only their own scripts and no framing, and the service runs with `NoNewPrivileges`. | |

About the token: it is a random string kept in `~/.local/state/theater/ctl-token`, readable only by you, and it stays
the same across restarts. theater-ctld writes it into the pages it serves, so your browser can use it. That means any
program on this computer that can connect to 127.0.0.1:8765 can fetch a page and read the token; it is not a barrier
against programs already running here, including another user's on a shared computer. What it does stop is a page
from another web site making your browser press a button. [Foyer](https://github.com/praveenchandrahas/foyer) reads
the token from the file, as the same user.

Reading needs no token: the status, the level stream and the list of runs are open to any program on this computer.

!!! warning "autocal-web is different"
    `autocal-web`, the older results page, has **no token**. It checks `Host` and `Origin` too, and asks for
    `{"confirm": "APPLY"}` before applying. `--bind` can make it listen on the network, where anyone who can reach it
    can start a measurement or apply a run; it prints a warning when you do that. Don't, except on a network you trust
    completely.
