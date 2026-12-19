# Scenario and architecture notes

## Narrative

Students have made the kitchen equipment RCID-capable. A teacher asks Mitra, their kitchen-assistant robot, to prepare a dish for a stated number of students and teachers by a deadline. Mitra turns the request into an objective, obtains a candidate recipe from the kitchen computer, checks ingredient and appliance evidence, and proposes a task configuration. The appliance participants retain their own capability and authority boundaries.

## Message / decision flow

```mermaid
flowchart TD
  T[Teacher: spoken order] --> S[Simulated English STT transcript]
  S --> M[Mitra CCI: interpret objective]
  M --> K[Kitchen computer: recipe catalogue]
  K --> M
  M --> V[Vision station: pantry estimate]
  M --> F[Fridge: inventory and freshness]
  M --> D[Discover appliance participants]
  D --> N[Negotiate task plan]
  N --> C{Capabilities, freshness, local grants, protocol?}
  C -->|All pass| X[Participant-local task acceptance]
  C -->|Blocker| R[Correction / adapter / replenish / reconfigure]
  R --> N
  X --> E[Simulated task execution trace]
  E --> Z[Objective completion / event ledger]
```

## Why the OSGi case matters

The oven exposes an OSGi operational interface while the coordinating robot initially lacks a matching adapter. The kitchen computer supplies a translation path from the proposed task representation to an oven-specific command representation. This only addresses protocol representation. It does not make the oven accept the task, grant permission, reserve resources, or bypass device-local safety checks. The simulator records the adapter event separately from participant acceptance.

## Success and failure evidence

Success means the simulator's prerequisite checks pass and a deterministic task trace is recorded. Failure scenarios include offline participants, stale information, inadequate inventory, denied local action, unavailable recipe source, inconsistent perception evidence, and an initially unknown protocol. Recovery produces a new proposed configuration; previous acceptance is not silently reused.

## Next engineering increment

1. Replace simulated STT with a real microphone/STT component while preserving a text-input fallback.
2. Define a versioned, vendor-neutral capability/task descriptor and explicit semantic mappings.
3. Add device-specific Wi-Fi/Bluetooth adapters in a sandbox; initially use read-only discovery and status.
4. Add a controlled recipe-source connector with provenance, rating policy and recipe version pinning.
5. Add a real vision model with calibrated uncertainty and human confirmation for ambiguous quantities.
6. Add identity, authenticated messaging, replay protection, expiry, revocation and participant-local policy enforcement.
7. Test on hardware-in-the-loop with physical interlocks and emergency stop independent of RCID.

These are future implementation steps, not features claimed by this PoC.
