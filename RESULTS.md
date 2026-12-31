# AnyCell · six circuits through one checker

**First attempt — 3 PROVED, 1 REFUTED, 2 UNDECIDED.** A global parameter lookup bug stopped the level shifter and latch at MOS widths. After one parser fix, on the [same frozen inputs](first.sha256), **4 PROVED, 2 REFUTED, 0 UNDECIDED**. No individual circuit solver or barrier was written. The six files were frozen by digest before the first run, without a trial simulation.

**Keep the topology and change the read time.** The level shifter meets both limits throughout **95–115 ps** with at least 2.98 mV spare. The keeper meets its limit throughout **60–80 ps** with at least 19.56 mV spare. These are [separate](extra/level_late.json) [follow-ups](extra/keeper_late.json), sufficient windows with the original uncertainty and loads. The earlier claims really fail.

| Circuit and original strict claim, V and ps | Checked verdict after fix | Wall s | Misses / 10,000 |
|---|---|---:|---:|
| [Level](cases/level.json) y > .8 and x < .2, 72–90 | REFUTED, y ≤ .795653 at 72 for one input | .914 | 140 |
| [Latch](cases/latch.json) q − qb > .70 forever | PROVED, gap > .81326 | .006 | 0 |
| [Pass mux](cases/mux.json) y > .8 and z < .2, 65–90 | PROVED, y > .94592 and z < .11835 | .185 | 0 |
| [Keeper](cases/keeper.json) y > .7, 30–60 | REFUTED, y ≤ .359507 at 30 for one input | .188 | 10,000 |
| [Follower](cases/follower.json) .39 < o < .49, 85–110 | PROVED, .39819 < o < .48858 | .084 | 0 |
| [6T SRAM](cases/sram.json) q > .75 and qb < .2 through read forever | PROVED, q > .94609 and qb < .15056 | .020 | 0 |

**Model.** These are new sizings and stimuli of [published topologies](PRIOR.md). One data pattern or polarity per deck. DC supply 0.97–1.03 V, 0–70 °C, ±15 mV independent gate shifts (one SRAM access ±20 mV), selected shunts about ±10%, 0.02 fC absolute injection per state per sliding 10 ps. Fixed waveform amplitudes, ideal observation. SRAM uses stiff high bit lines. Five cases use the illustrative alpha-two law. The latch uses a simulated table of that law with a uniform error band. The archived 45 nm law has a [separate restricted example](extra/legacy.sp). No silicon inference.

**Failure evidence.** Each witness is a legal singleton with a rigorously enclosed violation. ngspice-47 yielded [0.777238 V](evidence/level.cir) and [0.291652 V](evidence/keeper.cir) respectively. The simulations used seeded uniform draws and periodic signed 2 ps noise pulses. Midpoint steps 0.25 and 0.125 ps agreed on all counts. No sampled violation of any proof, including later windows. Forever was sampled to 150 ps only. M4 times include search and checking, excluding simulation and Lean.

**Trust and scope.** Interval tables and analog reachability predate this work. The useful result is a common SPICE-to-certificate implementation for separable charges, with moving interval faces and the same containment test for a concrete failure. [Lean](proof/Apply.lean) checks the conditional comparison and 4,304 integer relations across ten certificates. The [proof](PROOF.md) depends on correct parsing, device enclosures, assembly, physical balance and row matching. [83 corrupted inputs and certificates](evidence/refusals.txt) are refused.

## Second review

A second AI reviewer, with no part in the program, looked for a PROVED that is false. No human reviewed either.

**Under the stated laws: none found.** A [second simulator](second.py), written from the equations with its own deck reader, ran each circuit about 10,000 times at corners of the ranges and 10,000 times at uniform draws (follower: all 1,024 corners), then climbed from the worst corner. Injected pulses end just before the reading times.

| Certificate | Least spare proved, mV | Worst spare found, mV |
|---|---:|---:|
| Latch | 113.27 | 116.15 |
| Mux, y and z | 145.93 and 81.66 | 151.32 and 113.44 |
| Follower, low and high | 8.20 and 1.43 | 16.65 and 9.02 |
| SRAM, q and qb | 196.09 and 49.44 | 196.35 and 59.54 |
| Level, later window, y and x | 2.98 and 194.05 | 47.94 and 196.50 |
| Keeper, later window | 19.57 | 130.36 |
| Five states | 167.24 | 204.99 |
| Legacy | 373.75 | 376.05 |

A further 392 certificates of random circuits were tested face by face, and 49 more after tightening them until the checker refused. None was contradicted. The same campaign caught six out of six faults planted in the program. One of them, ignoring the corners of a source inside a time step, showed in only 1 of 168 circuits, so rare faults of that kind could escape it.

**In reading the deck: five misreadings found, all mended.** The same text meant one circuit to AnyCell and another to ngspice, so PROVED was given for a node that ngspice puts at 0 V, or far below the claimed bound.

1. A form feed, vertical tab, lone carriage return or one of three separator characters inside a comment ended the comment.
2. The node name `gnd` was an ordinary node.
3. A comment starting `*#` is a live command in ngspice.
4. A parameter named like a number, `.param 1u=1m`, replaced that number inside braces.
5. A parameter named `temper`, `time` or `hertz` used as an R or C value is the simulator's own variable in ngspice. With `.param temper=5k`, PROVED above 0.5 V, ngspice 0.027 V.

All five are now refused. Also mended: forward-biased bulk diodes passed without a word, loads in farads or budgets in coulombs were accepted, and the verdict did not name its law. All ten earlier certificates are unchanged byte for byte. After the mends, 4,321 random hierarchical decks of R, C, V and I gave ngspice values inside the certified box at every node.
