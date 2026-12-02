# J06 — Virtual CAN Network & ECU Integration

## Scope
Academic simulation only. J03 plant, J04 sensors and J05 controller are reused without changes. No physical CAN interface, vehicle or real-world message definitions. Six logical endpoints in one Python process use python-can VirtualBus. The scheduler is synchronous and uses simulation time (100 ms), not a wall-clock timing guarantee. Four standard 11-bit-ID classical CAN messages, each 8 bytes. IDs are fictional. No bus arbitration, bit timing, electrical errors, real-time performance, sender authentication or cryptographic security is modeled.

```mermaid
flowchart TD
 P[Vehicle plant J03] --> R[Radar ECU / J04]
 P --> C[Camera ECU / J04]
 P --> V[Vehicle ECU / ideal ego speed]
 R --> B[Virtual CAN]
 C --> B
 V --> B
 B --> A[AEB ECU / decode, freshness, fusion, J05]
 A --> B
 B --> K[Brake ECU / decode, freshness]
 B --> M[Passive monitor / frame trace]
 K --> P
```

## Message definitions
See `configs/can/trustguard.dbc`. All signals little-endian. IDs 0x100 RadarObservation, 0x101 CameraObservation, 0x102 EgoSpeed, 0x103 BrakeRequest. Distance resolution 0.001 m, quality 0.01, ego speed 0.001 m/s, brake 0.01 percentage points. Sensor status: 0 OK, 1 OUT_OF_RANGE, 2 DROPOUT. Missing distance is encoded as zero with non-OK status and quality zero, decoded as None; zero with OK is a valid measurement. AEB state codes 0 INITIALIZING, 1 NORMAL, 2 WARNING, 3 BRAKING, 4 UNAVAILABLE. All messages include a 24-bit Tick (100 ms) and 8-bit Counter, incremented each cycle modulo 256. Tick rollover is outside the scenario horizon. Reserved bits ignored, no application CRC. Simulation timestamp is not authenticated; a CAN ID does not identify the actual sender.

## Cycle
1. Plant produces sample; radar/camera and vehicle ECU publish observations on the virtual bus.
2. AEB receives decoded frames, checks sequence/freshness and selects current-cycle observations only. Missing sensor values become unavailable, never fabricated distances. Ego speed is nominal ideal odometry encoded on CAN, not target truth. Quantized ego speed is clamped at the J03 maximum.
3. J04 fusion and J05 AEB produce a request which is encoded and sent over the same bus.
4. Brake ECU consumes current-cycle accepted request. Missing request yields zero brake in this baseline only; this is not a validated safety reaction. The plant advances. Passive monitor records the actual encoded frames.

## Monitoring and traceability
FSR-02 / TC-02: age above three ticks (> 300 ms) is stale, exactly 300 ms still fresh; missing at startup explicitly reported. Consumer policy stricter: no reuse of previous-cycle messages. CSR-01 / TC-09: future, stale, old/duplicate, repeated counter and counter mismatch rejected; sequence gap reported, fresh forward jump accepted; 255→0 allowed. Initial frame establishes reference; monitor detects observable inconsistencies, not the identity or intent of a sender. A repeated counter after exactly 256 ticks can be a valid rollover with gaps. FSR-06 remains partially addressed: range and state consistency checked, not authenticated authorization. J10/J11 will implement independent supervisory protection. The passive trace is not yet a full cybersecurity detector. No conclusion of attack from these checks alone.

## Validation
Reuse eight `scenarios/j05/*.json` without modification; compare J05 direct controller with J06 CAN controller on identical initial conditions and seeds. Each decision cycle sends four frames; no frames after terminal sample. Quantization may change trajectories, so compare collision outcomes and report gap delta, not assert identical floats. The runner returns failure for unexpected frame counts, invalid frames, network events or changed collision outcomes. Tests include software routing doubles (with and without approximated quantization), monitoring, actual DBC and virtual bus exchange, channel isolation, and eight actual CAN loops. Doubles are explicitly not CAN evidence. Run the whole suite on Windows with the existing environment. 58 new tests, 211 cumulative expected. Local preparation: 42 new non-CAN tests and 149 prior non-environment tests passed (191 total); 16 actual CAN tests and 4 J01 environment tests not executed here because target dependencies/Python unavailable. No claim of CAN validation until target passes.

## Evidence
`python scripts/run_j06.py`: per scenario trace CSV (actual payload hex), trajectory CSV, JSON summary, PNG comparison; global summary.json. Store reviewed summary under docs/validation/J06_summary.json; preserve raw reports locally. The trace has no real vehicle data. Do not label simulation ticks as measured transmission latency or infer real-world safety. Planned next J07: simulated fault and SOTIF injection; no real vehicle connectivity.
