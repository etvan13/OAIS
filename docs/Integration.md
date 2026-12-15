# Application integration

## Getting started

Run from the project root with Python 3. Connected PTY sessions currently require a POSIX environment such as Linux or WSL. Install `pexpect` if you want to run the PTY integration tests.

```bash
python3 main.py                             # BASE connected to OAIS
python3 main.py --connection counterless    # Example host without coordinates
python3 main.py --connection standalone     # OAIS independently
python3 main.py --mode oais                  # Legacy standalone alias
python3 main.py --mode base                  # BASE independently
python3 main.py --start "3 0 0 0 0 0"        # Starting BASE coordinate
python3 main.py --data-dir ./test-data/oais --base-data-dir ./test-data/base
```

BASE may also be launched directly using `python3 Base/Base_Terminal.py`.

In a connected session, `oais` switches to OAIS, `return` resumes the host, and `oais <command>` invokes an OAIS command directly from the host. Host `exit` ends the connected session. OAIS `exit` at its top-level prompt returns to the host.

## Connecting other programs

The `meta/Connections/` directory contains the currently supported connection methods:

- `Base.py`: connects OAIS to the independent BASE terminal and forwards native coordinates.
- `Counterless.py`: connects OAIS to a simple demonstration host without coordinates or a DataManager.
- `Standalone.py`: launches OAIS without an external host.

A minimal counterless observation can look like:

```
{"type": "command", "source": "myprogram", "value": "help", "success": True}
```

OAIS generates a source position from observed commands when native coordinates are absent. With `k**2` active, three observed commands from a fresh zero position advance the synthetic source to 3 and the Virtual Counter to 9. Connections may optionally supply signed `movement` or native coordinates.

To try this:

```
python3 main.py --connection counterless
```

```
oais sticky start
oais function k**2
ping
help
echo testing
oais navigator status
oais sticky save counterless_test
oais replay trace counterless_test
```

To add a connection, create a class in `meta/Connections/`, implement its `run()` method and the relevant host/event/prompt methods using an existing connection as a template, and register it in `MetaTerminal.__init__`:

```
self.register("myprogram", "meta.Connections.MyProgram:MyProgramConnection")
```

Then select it using `python3 main.py --connection myprogram`. Connections are loaded only when selected. Observed-host connections currently use `self.meta.run_connected(self)` and supply a recognizable completion boundary. Meta forwards completed command events and waits for OAIS acknowledgement before displaying the next host prompt.

The counterless example is not a general shell or OS input monitor. OAIS currently observes inputs routed through its connection; arbitrary-process and keyboard-level observation remain future work.

## Persistence and migration

OAIS data belongs in `oais/Data/`; BASE data belongs in `Base/Base_Data/`. These directories are independent. Preserve runtime data separately when upgrading the source code.

Live `virtual_coordinate.json` retains the projected position, source, root pole, and nested `k` stack, with optional mode flags. Restoration reconstructs the navigation mathematics but begins a new deterministic runtime history segment. Counterless sessions can resume their synthetic source position and function context with the same data directory. Switching source types can rebase the live context. Saved notes are scoped by terminal ID under `terminal_data/`.

Older installations used `oais/Base_Data/`. The BASE connection attempts to migrate that directory if the new destination contains no data; it does not overwrite or merge populated destinations. Explicit `--base-data-dir` disables this migration. `oais/runtime.py` remains as a compatibility import for Meta.

Older v4 read-only paths and compact notes without modern private plans have separate legacy-reader requirements. Existing legacy pole objects are not automatically removed. The historical pole migration utility is absent from this snapshot; no automatic pruning is performed.

## Spacecraft

Spacecraft calls OAIS engines directly without a Meta connection. It uses independent data roots. See [Spacecraft](../Spacecraft/README.md).
