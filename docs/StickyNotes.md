# Sticky Notes and Replay

The core supports legacy and modern command/data recordings as well as spatial paths. The following sections describe the command recording interface; spatial paths are documented separately below.

## Sticky Notes

A Sticky Note is an ordered record of a traversal, not simply a text message attached to a coordinate. It preserves the commands and navigation context needed to inspect a path, including paths that revisit the same real position.

```text
oais sticky start
oais function k**2
help
help
help
backwards
oais sticky save example_path
```

Recording does not reset navigation or create a pole. `sticky stop` stops recording, and `sticky save <title>` commits a temporary path to storage. Modern notes preserve a portable `start_state`, function definitions, ordered command plan, sources, and navigation operations. A text export is also generated under `oais/Exports/sticky_notes/`.

The current recording policy preserves host commands and relevant OAIS navigation operations according to recording scope; it does not yet preserve every informational OAIS command.

A planned extension is to record complete interaction histories while marking each event with a functional-path flag. Functional events would be displayed by default; users could reveal or reclassify other events without losing their original order. Display visibility and permission to execute an event must remain separate, especially for commands that save notes or control Replay.

### History and storage

Modern Sticky Notes use terminal-owned ordered plans alongside compact command blocks stored at coordinates. The public blocks do not contain the complete note plan or event numbering.

BLAKE2b-derived path universes distinguish different recorded histories, including repeated visits to the same coordinate. Each recorded event can produce a new history identity even when the real position does not change. This is a history-addressing mechanism, not a guarantee of confidentiality or encryption.

Function definitions are obtained from recorded in-memory events; new saves do not create legacy `pole_function` objects in shared coordinate data.

### From command paths to narrative paths (proposed)

The same abstraction can extend beyond executable commands. A conversation, scientific observation log, or collection of documents can be represented as addressable blocks. A Sticky Note could then preserve the ordered selection of blocks that forms a particular narrative or line of reasoning.

```text
Stored blocks:     A    B    C    D    E

Original path:    A -> B -> C -> D -> E
Alternative path: A -> C -> E
Research path:    D -> B -> D -> C
```

These are different ordered paths through shared information, not necessarily separate copies of the information. Repeated visits remain meaningful. The original conversation order should remain recoverable even when new paths are created.

A future narrative builder could allow manual exploration, selection, and rearrangement of existing blocks into new Sticky Notes. Random or semantic navigation could help discover candidate relationships, but the chosen order and its provenance should be explicitly saved. This is a proposed extension, not a claim that the current command recorder already implements conversational memory.

## Replay

Replay currently provides **read-only inspection** of saved Sticky Notes. It does not re-execute commands or advance any Counter. Modern Replay reads the terminal-owned ordered plan, so repeated coordinates and zero-movement events remain in sequence.

From a connected host:

```
oais replay list
oais replay example_path
oais replay trace example_path
oais replay load example_path
oais replay next 3
oais replay all
oais replay reset
```

`oais replay` opens the interactive note browser. Inside its `Replay>` prompt, omit both prefixes:

```
list
load example_path
next 3
status
all
reset
trace example_path
exit
```

A title or note number displays that note's complete saved command sequence. `sticky read <title>` can also inspect modern plans, and `replay data <six digits>` reads coordinate-associated messages.

Executable Replay is a future objective. Reusing an existing procedure without another AI inference is one motivation for developing it, but safe execution will require explicit controls for side effects, external program state, and errors.

### From replay to reusable procedures (proposed)

Read-only inspection, simulation, and execution should be separate operations. A stored path is evidence of a previous traversal, not proof that its commands will have the same effects under changed conditions.

A future executable procedure should establish its required initial state, check permissions and relevant preconditions, execute only authorized events, observe outcomes, and stop or request intervention when assumptions fail. Commands that merely inspect a note, change recording scope, or manage Replay should not automatically become executable steps.

An AI model could help discover a procedure or adapt it to a new context, while a deterministic runtime handles approved execution and verification where possible. This is the intended route toward reducing repeated inference rather than eliminating reasoning altogether.

## Spatial paths (Spacecraft)

OAIS stores ordered coordinates or a functional descriptor as a typed object at its virtual real coordinate. The index contains only storage coordinate and title. In FOLLOW mode the coordinate mirrors the external host; in FREE mode it can be independent. Newly saved paths have no target-space binding. Old target-space fields are ignored during recovery.

See the [Spacecraft storage reference](../Spacecraft/README.md#oais-interface-and-storage). Nested spatial notes and persistent maps are not implemented.
