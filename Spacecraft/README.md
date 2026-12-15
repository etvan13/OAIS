# OAIS Spacecraft — foundational implementation

A single spacecraft with one position in one connected coordinate space. Direct navigation is the default; Functional and Gear are independent command terminals with their own command dictionaries, help, display and `run()` loops. Sequence is entered when recovering a list. OAIS owns permanent relationships, not the external data.

## Launch

From the repository root:

```sh
python -m Spacecraft.spacecraft_terminal
python -m unittest Spacecraft.test_spacecraft -v
```

Direct script launch also works: `python Spacecraft/spacecraft_terminal.py`. No third-party dependencies are required. For a read-only example with disposable OAIS memory:

```sh
python -m Spacecraft.spacecraft_terminal --space Spacecraft/examples --memory demo_memory
```

`--space` selects a Data root containing `coordinate_data` (or that directory itself). External spaces are read-only unless `--write` is specified. Without `--space`, Spacecraft/Data is writable. `--memory` selects independent OAIS storage (default `oais/Data`). Roots must not overlap. `connect PATH` attaches another read-only space and refuses if an unsaved coordinate list exists. `--coordinate` selects the initial spacecraft position; `--memory-coordinate` starts OAIS in FREE mode at the specified position. Otherwise OAIS starts in FOLLOW.

## First experience: ordered list

At the root:

```text
help
go 1 0 0 0 0 0
collect
go 4 0 0 0 0 0
collect
go 9 0 0 0 0 0
collect
collection
save "First Journey"
notes
load "First Journey"
forward
forward
backward
back
exit
```

Collect explicitly appends the current coordinate, including duplicates; movement and reads do not collect. Undo removes the last selection; clear discards the draft. Successful save clears the list; failed save retains it. `load` starts at the first encounter; sequence movement stops at both ends and exits at the last visited coordinate. `notes` numbers all spatial notes in the shared OAIS standalone archive; use the number to disambiguate titles. Spatial notes can be applied to any connected space; there is no target-space check. A missing destination is still a valid coordinate and pings as empty. `write "Title"` prompts for one line of message data and never automatically collects.

## Functional drive

```text
go 17 0 0 0 0 0
functional
function quadratic
collect
forward 5
save "Quadratic Journey"
back
notes
load "Quadratic Journey"
forward 5
backward
back
```

The origin is 17; steps 0 to 5 produce 17, 18, 21, 26, 33, 42 in the first coordinate digit. OAIS's validated evaluator computes `g(k)-g(0)` and its address converters handle carry. `function` lists presets: linear, quadratic, cubic, backward, constant and wave. Custom expressions use OAIS's safe integer expression language, e.g. `function 2*k**2`; `function reverse quadratic` flips orientation. Selecting a new function reanchors at the current position. `forward` increases depth in free flight; `backward` retraces, stopping at zero. A reverse-oriented drive may decrease the physical address. Per-command counts 1–1000 are accepted. Each accepted step pings the new coordinate. Universe zero only; attempts to cross it stop without moving beyond it.

`collect` starts one functional segment at the current depth. Save records its original origin, exact OAIS function definition and start/end depths; it does not store every coordinate, nor does it preserve arbitrary excursions or backtracking history. A decreasing depth interval is supported; forward during replay follows the saved interval toward its end. Save or clear before changing functions; an unsaved functional capture prompts before back. Maximum saved segment length 10,000 steps, with validation of intermediate positions. OAIS evaluator also bounds depth and expression complexity. Multi-drive paths are deliberately deferred. The root/gear list draft is independent of a functional capture.

## Gear

`gear` starts aligned to the current coordinate's innermost gear. `left` and `right` wrap between occupied slots; `out` inspects a parent gear; `in` descends or commits a selected leaf coordinate; `root` goes to the outermost gear display; `align` returns the view to the actual position; `select DIGIT` changes bearing. Leaf left/right visits the coordinate; selecting a leaf then `in` also permits a vacant coordinate. Upper-level gear movement only inspects a branch and does not change the actual counter. `collect` always captures the committed coordinate, never an incomplete prefix. Gear shares the root draft and `save` behavior. Fresh 60-slot pings display `[1]` or `[0]` at the selected bearing; at the innermost level the shared JSON is loaded once per observation. No scan cache, power modes or persistent map. A directory/file at outer levels is a detected structural branch, not proof of nonempty descendant content.

## OAIS interface and storage

The spacecraft uses OAIS Counter, VirtualCounter, DataManager, NavigatorEngine, StickyNoteEngine and ReplayEngine directly. `oais` displays virtual position; `oais hold` freezes it, `oais follow` synchronizes it, and `oais go C1 C2 C3 C4 C5 C6` selects an independent memory position. Saving uses the virtual coordinate at save time.

The spatial index is `Data/terminal_data/oais_standalone/sticky_notes_spatial.json` under the OAIS root (not the spacecraft). It contains only `{"notes":[{"coordinate":"0 0 0 0 0 0","title":"First Journey"}]}`. The actual path lives in `Data/coordinate_data/0/0/0/0/0.json` at the full coordinate key, `objects.spatial_sticky_note`, using the title as the object ID. The two formats are `ordered_coordinates_v1` (`points` array) and `functional_path_v1` (origin, definition, start_step, end_step). New notes contain no target-space field; old fields are ignored during recovery. Additional JSON metadata can be supplied to the engine, but tag selection and block-specific keys are not part of this UI. Exact coordinate/title pairs are unique. The same title at another storage coordinate is permitted. Payload is written before its index; an interrupted index write can be retried with identical data. The two files are not a single atomic transaction; concurrent multi-process writers and orphan discovery are not implemented. Use one writer per archive. No migration of legacy paths or external memory formats is attempted.

OAIS's own CLI can inspect spatial notes using `sticky paths` / `sticky pathread 1` where its terminal supports the `sticky` command (or `paths` / `pathread 1` inside its Sticky Note menu). Spacecraft uses the engine directly; it does not require the optional meta runtime. The full OAIS repository is still needed for running its own legacy interfaces and tests. A separate regression run used the earlier full repository's conversation importer helper.

## Tests and limitations

Run the spacecraft integration suite using the command above. Space identity is not enforced; select appropriate notes for the connected space. Higher nested notes, maps, Kaus, velocity, autonomous navigation, universe-specific storage, custom block references, multi-drive histories and simultaneous writes are deliberately deferred. No source from DEEP's sophisticated cockpit is imported; its separation of movement, collection and explicit storage is retained.
