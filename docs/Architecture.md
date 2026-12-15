# OAIS architecture

## Why OAIS exists

An intelligent system should be able to make use of what has already been learned. If a procedure has been discovered, performed, and verified, it should not necessarily require another generative inference to reproduce it. Likewise, information should remain useful beyond the conversation or program session in which it originated.

OAIS investigates an alternative to treating computational experience as a disposable sequence of inputs and outputs. It separates the information itself, the location at which it is accessible, the history through which it was reached, and the procedure that may be used to reach or reproduce it again.

The central question is whether a small, structured runtime can allow intelligence to allocate more of its limited resources to unfamiliar problems while relying on preserved, validated experience for familiar ones. Any reduction in inference cost, memory consumption, or energy use must ultimately be established through measurement.

In a future spacecraft setting, this could support mission observations, diagnostic histories, navigation assistance, resource-management procedures, and crew decision-making. Independent safety mechanisms and human oversight remain essential; the ability to remember a procedure is not evidence that executing it is safe.

## Architectural principles

- **Observation precedes intervention.** OAIS can be connected to a program without that program adopting OAIS's coordinate system. Observing an event does not authorize changing the observed system.
- **The host owns its authoritative state.** OAIS's mathematical representation is not a replacement for the actual state of an external program or spacecraft.
- **Position is not history.** Two traversals may occupy the same real coordinate while retaining distinct histories. Returning to a coordinate does not undo a command or its side effects.
- **Navigation is distinct from storage.** The Navigator determines traversal; DataManager preserves information; Sticky Notes establish ordered relationships; Replay inspects those relationships.
- **Preserve before interpreting.** A future AI layer should be able to interpret and summarize recorded experience without silently replacing the underlying evidence.
- **Intelligence is a layer, not a prerequisite.** The core should remain useful without a language model, network connection, or continuous inference.
- **Interfaces are replaceable.** A terminal, graphical cockpit, or future agent interface should observe and invoke backend behavior rather than own the mathematical state.

## Core architecture

| Component           | Responsibility                                                                                     |
| ------------------- | -------------------------------------------------------------------------------------------------- |
| **Meta Terminal**   | Selects connections, manages sessions, routes input, and forwards observations to OAIS.            |
| **OAIS Terminal**   | Provides the command interface and manages OAIS's independent Counter and observed source context. |
| **Virtual Counter** | Represents progression through an independent mathematical coordinate space.                       |
| **Navigator**       | Defines functional trajectories, nested layers, and forward/reverse traversal.                     |
| **Sticky Note**     | Preserves ordered paths and their navigation context.                                              |
| **Replay**          | Retrieves and inspects saved paths without executing them.                                         |
| **DataManager**     | Stores coordinate-associated information and terminal-owned records.                               |
| **BASE**            | An independent example terminal with native coordinates and data storage.                          |

Meta is not another interactive command prompt. It is organized like a command-based terminal, with connection classes exposing `run()` methods. Meta owns no Counter or DataManager; the connected program and OAIS retain their own responsibilities.

```text
main.py
   |
Meta Terminal --- selected connection --- Observed program
   |                                           |
   +---------- normalized observations <------+
   |
OAIS Terminal
   |-- Counter / Virtual Counter
   |-- Navigator
   |-- Sticky Note / Replay
   +-- DataManager
```

OAIS can also operate without an external program. A connected program does not need to understand OAIS or implement its coordinate system.

The components form a basic observation-to-memory pipeline: Meta receives observations, OAIS interprets progression, the Navigator supplies the coordinate context, and Sticky Notes preserve selected sequences for Replay. This is the foundation on which future reasoning and action layers can be built.

## Spacecraft application

Spacecraft owns one external Counter and DataManager. Each navigation command has its own terminal interface and shares the spacecraft state. OAIS observes committed movement through VirtualCounter and stores spatial relationships in a separate memory root. See [Spacecraft](../Spacecraft/README.md).

## Longer-term intelligence architecture (research direction)

OAIS is intended to develop from an observer and navigator into a system capable of using its own recorded experience. The following is a conceptual architecture, not a description of implemented modules:

```text
Observed programs / sensors / crew input
                  |
                  v
          Connection / observation
                  |
                  v
       Coordinate state + event records
                  |
                  v
       Sticky Notes / indexed memory
                  |
                  v
       Retrieval / reasoning / task state
                  |
                  v
       Proposed or simulated procedure
                  |
                  v
       Authorization / validation gate
                  |
                  v
       Controlled action + verification
                  |
                  +----> new observations
```

Three related research directions follow from this structure:

**Navigable memory.** Preserve raw blocks and their relationships, then build rolling windows and hierarchical checkpoints over long histories. Recent information can remain detailed while older information is summarized at progressively broader resolutions. Summaries should refer back to recoverable source records rather than become the only surviving representation.

**Task-directed observation.** A future task layer could maintain objectives, relevant observations, unresolved questions, and completion criteria. An anomaly may contribute to an existing task without requiring immediate action or a new inference. This would allow OAIS to accumulate evidence across interactions and prioritize work when resources permit.

**Counterfactual navigation.** A future reasoning layer could construct candidate paths in isolated state, compare their predicted outcomes, and retrieve related procedures before proposing real actions. Such paths must remain distinguishable from observed history. Simulated execution must not mutate the authoritative host state, and successful simulation alone must not authorize a real command.

Together these directions suggest a system in which memory, reasoning, and action share a common representation of experience, while retaining distinct responsibilities and safety boundaries.

## Next steps

An optional graphical cockpit, nested notes, space recognition and persistent mapping are future work. Autonomous action and resource savings remain research goals, not demonstrated capabilities.
