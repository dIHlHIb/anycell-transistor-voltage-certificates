# AnyCell

**Give it a small transistor circuit (2 to 5 nodes, a SPICE-subset deck) and a claim about its voltages. It answers PROVED with a certificate, REFUTED with a concrete failing case, or UNDECIDED.** On six textbook circuits fixed in advance: 4 PROVED, 2 REFUTED ([table](RESULTS.md)). All ten shipped certificates replay with one command.

PROVED is a statement about the transistor law named in the verdict, not about silicon and not about a foundry model:

- The law `alpha` is an illustrative square law. `table` is a table made from it. `legacy` is a restricted archive of a 45 nm comparison law.
- Every claim is conditional on the ranges in the claim file: supply, temperature, gate offsets, loads, start voltages, injected charge.
- The deck reader, the circuit equations and the interval laws are trusted Python. Lean checks the comparison argument and the integer arithmetic of the shipped certificates, not the translation from circuit to inequalities ([what is and is not checked](PROOF.md#what-lean-does-not-check)).

**Made by AI. No human has reviewed the code, the proof or this text.** A second AI reviewer looked for false proofs and mended what it found ([RESULTS.md](RESULTS.md#second-review)).

## First verdict

Python 3.10 or later suffices for solving and checking. There is no installer, compiler, network call or model download. On the test machine the first example runs in under a second.

```sh
python3 -B solve.py cases/mux.sp cases/mux.json my-proof.json
python3 -B check.py cases/mux.sp cases/mux.json my-proof.json
```

Expect `PROVED under the alpha law`. From 65 through 90 ps, the pass node is above 0.8 V and the inverting receiver below 0.2 V, with 145.928 and 81.657 mV spare respectively. The output name must be fresh and end in `.json`. The checker takes the **original** two inputs and a proposed certificate. It imports no search code. Editing even a comment changes the binding.

```sh
python3 -B solve.py cases/keeper.sp cases/keeper.json miss.json
python3 -B check.py cases/keeper.sp cases/keeper.json miss.json
ngspice -n -b miss.cir
python3 -B solve.py cases/latch.sp extra/tight.json tight.json
```

The keeper is `REFUTED`. Its JSON specifies a legal point with zero disturbance and a checked enclosing trace proving failure. The optional simulator command should report a positive `violation` near 0.40835 V at 30 ps. The flattened deck implements this model with behavioral sources. Names are mapped in its second line. Simulator integration and decimal conversion are approximate. The last command gives `UNDECIDED` at 0 ps, q versus qb, about −3.734 mV spare. There is no certificate in that case. A search failure establishes neither truth nor falsity. `REFUSED` means bad or unsupported input or a failed certificate check.

## Write a deck

Use [level](cases/level.sp) for a differential pair, [mux](cases/mux.sp) for hierarchy, [five](extra/five.sp) for coupling and current sources. Start with a `*` title, end with `.end`. One statement per line. Whitespace separates fields. Whole-line `*` comments only, except `*#` and `*ng_script`, which ngspice would execute. Printable ASCII, tabs, LF or CRLF. ASCII names use letters, digits and underscores. The parser folds to lowercase. Ground is exactly `0`. The name `gnd` is refused, because SPICE takes it for ground, and so are `temper`, `time` and `hertz`, which are live variables in ngspice. Every voltage node other than ground and an ideal V-source pin counts as a state. Use 2–5 states, **each with at least one grounded capacitor**.

| Input form | Meaning |
|---|---|
| `M1 d g s b n W=800n L=100n` | Four-terminal n or p, bulk on DC or ground. W and L required in metres. Model selection in JSON. |
| `C1 q 0 5f`, `C2 q qb 1f` | Fixed positive shunt or mutual capacitance in F, optionally ranged. |
| `R1 a b 10k` | Positive resistance in Ω. |
| `V1 a 0 DC 1` | One grounded ideal driver per pin. `DC` may be omitted. |
| `I1 a b PWL(0 0 3p 10u 7p 0)` | Positive current in A from a to b. PWL starts at zero time, strictly increasing times, last value held. |
| `Vs sel 0 PULSE(0 1 2p 4p 4p 95p 200p)` | Low, high, delay, rise, fall, width, period. Positive rise, fall and width. Width plus ramps at most one period. |
| `.param w0=1u` and `W={w0}` | Global parameters, names starting with a letter, prior definitions for parameter references. No expressions. |
| `.subckt inv a b h` … `.ends inv`, `X1 in out v inv` | Positional ports, internal nodes local, no local parameters. Define at top level. No recursion. |

Both V and I support DC, PWL and PULSE. Times in SPICE are seconds. Suffixes are `f p n u m k meg g`, with `m` meaning milli even in uppercase. Do not add unit letters. Numeric literals are exact decimals, including scientific notation. The names `n` and `p` select the built-in law, so ngspice needs your own `.model` cards to run such a deck, and there a bulk node must not share its model's name. No `.model`, `.include`, inline comments, continuation lines, dependent drivers, arbitrary expressions or SPICE initialization directives. Each input file is limited to 64 KiB. Expansion is limited to 256 elements including instances.

## Write the claim

Copy [the mux claim](cases/mux.json) and replace the fields below. Use lowercase flattened names. For example, the nMOS inside `X1` is `x1.mn`. Use a pair of equal numbers for a fixed value. All ranges are closed. Choices are independent and fixed for the run. Repeat a pin to share its voltage.

```json
{
  "law": "alpha",
  "supply": {"vdd": [0.97, 1.03]},
  "temperature": [0, 70],
  "mismatch": {"*": [-0.015, 0.015]},
  "loads": {"cy": [4.5, 5.5], "cz": [5.4, 6.6]},
  "initial": {"y": [0, 0.025], "z": [0.96, 1.02]},
  "window": 10,
  "budget": {"y": 0.02, "z": 0.02},
  "phases": [6, 90],
  "step": 1,
  "claims": [["above", "y", 0.8, 65, 90], ["below", "z", 0.2, 65, 90]]
}
```

- `supply` and `loads` override nominal **element** values by absolute ranges in V and fF. A load over 1000 times off its deck value is refused as a unit slip, as is a positive budget below 0.00001 fC. Unlisted parts retain nominal values. A DC range cannot be applied to a waveform. For example a 1 V pulse stays at its stated amplitude even if the DC rail changes.
- Temperature uses °C. For each MOS supply a gate offset in V, added before polarity conversion. `*` supplies defaults. See the per-device override for `maq` in [sram](cases/sram.json).
- Specify every state in `initial` (V) and `budget` (fC). The budget bounds the integral of absolute external current on **every sliding window** of the specified length in ps, including across phase boundaries. Zero disables that disturbance.
- `phases` lists increasing **absolute end times** in integer ps. Start at zero. Use `"inf"` only as the last end. Drive changes come from the deck. These ends split the proof grid. `step` is a positive integer ps, with shorter steps at boundaries. At most 10,000 slabs.
- All claims must hold throughout closed windows with integer ps endpoints. `above` and `below` are strict. `["order","q","qb",0.7,0,"inf"]` means $q-q_b>0.7$ V forever from 0. The infinite tail uses a stationary enclosure of all future waveforms.

## Replay

For the full numerical study use Python 3 with NumPy. Python 3.11 and NumPy 2.4.6 were tested. Run serially on a machine with free capacity.

```sh
nice -n 10 python3 -B replay.py
```

This regenerates certificates and ngspice inputs, compares them with the saved files, checks the arithmetic export, runs refusal and component tests, repeats the simulations at both resolutions, and holds all thirteen certificates against [a second simulator](second.py) that shares no code with the checker. It takes about half a minute on an M4, the full version under a minute. It stops at once if NumPy, Lean or ngspice is needed and missing. For the complete formal and simulator replay set `MATHLIB` to a built Mathlib v4.19.0 directory with dependencies, put Lean 4.19.0 and ngspice on PATH and append `--full`. No Lake update or package download occurs. The complete command in this directory is `nice -n 10 python3 -B replay.py --full`.

To check just a new certificate's arithmetic, run `python3 -B emit.py Custom.lean input.sp claim.json my-proof.json`. From this directory run `lean -j1 -o Rows.olean proof/Rows.lean` and `LEAN_PATH=. lean -j1 Custom.lean`. The integer check needs only Lean. The real proof additionally needs Mathlib. For the shipped cases see [the proof](PROOF.md), [prior work and circuit sources](PRIOR.md) and [the refusal tests](evidence/refusals.txt).

## Licence

[MIT](LICENSE), dIHlHIb. The 45 nm model card is not included. Its source and digest are in [ORIGIN.md](models/ORIGIN.md).

## Limits

- `alpha` is an illustrative alpha-power law with exponent two, symmetric terminal exchange and fixed linear parasitic charges. Temperature shifts the threshold. No body effect, subthreshold leakage, gate leakage, junction diodes, channel-length modulation, gate-to-drain coupling or nonlinear charge. Only this law has automatic counterexample search. It tries a midpoint, two corners and nine seeded corners through at most 300 steps.
- `table` interpolates a simulated 20 mV grid with a uniform current band. It shares the analytic model's origin. Overdrive and absolute drop must stay at most 2 V. See [the error derivation](PROOF.md).
- `legacy` queries archived intervals of the previous PTM-based comparison law. [Example](extra/legacy.sp). Only the drain can be a state. Fixed geometry 1 µm by 45 nm, 27 °C, source and body at 0 V for n or 1 V for p. Offset-adjusted DC gate entirely within −30 to 40 mV or 960 to 1030 mV, drain within −0.2 to 1.2 V, diagonal loads. Drain area 0.1 µm² and perimeter 1.3 µm are built in. In ngspice-47 the card itself gives drain currents inside the archived intervals at all 6,732 bias points tried, and drain capacitances up to 0.35% outside them at 463 of 3,360 points, so do not read a `legacy` verdict as one about an ngspice run. No card or BSIM code is needed. [Source hashes](models/ORIGIN.md).
- Bulk diodes are in no law. A deck in which one could be more than 0.3 V forward biased inside the proved box is refused or UNDECIDED.
- The shortest step is 1 ps. A small stack node next to a wide transistor is too fast for that: the [NAND](extra/nand.sp) is proved with 2 fF or more on its inner node and UNDECIDED with 1 fF.
- Read [the contract](PROOF.md) before implementing a different device. Replacing a model changes the proof assumptions. The checker shares the trusted parser, circuit assembly and interval laws with the search. Lean checks the mathematical core and exported arithmetic, conditional on that translation. Nothing here certifies silicon.
- No floating algebraic nodes, mutual capacitors to driven pins, impulses, adaptive clocks, event detectors, periodic reset proof, uncontrolled temperature drift or general charge Jacobian. Wide boxes, stiff feedback or coarse grids can exhaust the method. Use a shorter step if yours is above 1 ps. The rectangles may lose a decisive correlation. `UNDECIDED` reports a local obstruction, not a measured error.
