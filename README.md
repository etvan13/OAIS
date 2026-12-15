# OAIS — Onboard AI System

**A modular framework for observing, navigating, preserving and recovering computational experiences.**

OAIS (pronounced *wise*) is an experimental architecture for resource-constrained intelligence. It separates canonical information from the relationships used to discover and revisit it. Its long-term objective is to support onboard systems, including spacecraft, without requiring continuous AI inference. The current Python prototype is a memory and navigation framework, not an autonomous flight system or a trained AI model.

## Quickstart

From the repository root with Python 3 (no third-party packages required for Spacecraft):

```sh
python -m Spacecraft.spacecraft_terminal --space Spacecraft/examples --memory demo_memory
```

Try the following in the spacecraft prompt:

```text
go 1 0 0 0 0 0
collect
go 4 0 0 0 0 0
collect
save "First Journey"
notes
load "First Journey"
forward
back
exit
```

The spacecraft visits coordinates in a read-only example space; OAIS stores the relationship separately in `demo_memory/`. Use `functional` for mathematical navigation, `gear` for angular exploration and `help` in any terminal. See [Spacecraft usage](Spacecraft/README.md).

## How it works

```text
External coordinate space <--> Spacecraft (direct / functional / gear / sequence)
                                    |
                          VirtualCounter observation
                                    |
                                    v
                             OAIS memory space
                         Sticky Notes + Replay
```

- **Coordinate space:** six base-60 digits, least significant first; 46,656,000,000 positions per universe, allocated only as needed.
- **Navigation:** direct jumps, angular gears, validated mathematical functions and recovered ordered paths.
- **Sticky Notes:** save ordered coordinate references or a reproducible function; title and storage coordinate index the payload in OAIS. Existing command and typed-data notes are also supported.
- **VirtualCounter:** follow the observed spacecraft or hold an independent memory position.
- **Replay:** inspect saved records without executing host commands. Spacecraft separately traverses recovered spatial paths.

## Other entry points

```sh
python main.py --connection standalone    # OAIS alone
python main.py                           # BASE connected to OAIS
python main.py --connection counterless   # Host without native coordinates
python main.py --mode base                # BASE alone
```

Connected PTY sessions require POSIX (Linux/WSL); `pexpect` is optional for PTY tests. The Spacecraft terminal does not require the Meta runtime.

## Repository

| Directory | Purpose |
|---|---|
| `oais/` | Core storage, navigation, memory and replay |
| `Spacecraft/` | Example application using OAIS engines |
| `Base/` | Independent coordinate-aware host |
| `meta/` | Host connections and observation |
| `tools/` | Conversation import utility |
| `tests/` | Core and integration tests |
| `docs/` | Technical and historical documentation |

## Documentation

[Architecture](docs/Architecture.md) · [Navigation](docs/Navigation.md) · [Sticky Notes and Replay](docs/StickyNotes.md) · [Integration](docs/Integration.md) · [Typed data](docs/TypedData.md) · [Historical archive](docs/archive/)

## Development

```sh
python -m unittest Spacecraft.test_spacecraft -v
```

See [test guidance](tests/README.md) for the broader OAIS suite. Keep generated memory and counter state out of Git; preserve separate backups. The two Kaus seed blocks and spacecraft examples are intentional source-controlled data.

Next: optional graphical spacecraft, higher-layer relationships and persistent spatial mapping. Space recognition, autonomous procedures and measured resource savings remain future work.

[Changelog](CHANGELOG.md) · [License (SPUL)](license.md)
