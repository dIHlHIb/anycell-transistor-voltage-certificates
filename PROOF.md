# A finite test for small transistor networks

## Statement

Fix one accepted SPICE deck and claim file under the semantics below. A successful universal replay implies every stated strict inequality at **every real time** in its closed observation window for every allowed continuing solution. An infinite end means every finite time thereafter. A successful adverse replay implies the existence of an allowed solution violating a specified inequality at the printed time. It uses only the analytic law. Both statements assume correct translation, real-valued circuit semantics and sound device enclosures. Arithmetic in the Python checking path uses integers and rational numbers. Decimal display, search, random simulation and ngspice are outside this inference.

Parameters, shunts, body potentials, DC rails and physical gate offsets are fixed per trajectory. Voltage and current drivers have the specified continuous piecewise affine waveforms. Temperature is fixed. Observation draws no current. Times use ps, voltages V, currents mA, charges fC, capacitances fF. Positive independent source current flows from first terminal to second. For each state $i$ the balance is

$$\dot z_i=F_i(v,t)+u_i,\qquad z_i=\sum C_{ij}(v_i-v_j)+\sum Q_{i,\mathrm{term}}.$$

$F$ is net inflow from all devices, resistors and independent current sources. Ground is zero. Each external disturbance $u_i$ is locally integrable with $\int_s^t |u_i|\le B_i$ whenever $0\le s\le t$ and $t-s\le W$. The window runs across all phases. No impulse or voltage reset is permitted. Voltages and total charges are locally absolutely continuous, and balances hold almost everywhere. A table current may be any measurable selection. For a restricted law assume the stated local model through a potential first chart exit. Its prevention is part of the check.

## Device contract and implementation

No law contains the bulk diodes. For every slab the checker bounds each source and drain against its bulk over the whole collar box and refuses more than 0.3 V of forward bias. Below that the omitted current is neglected, not bounded.

The interface in [laws.py](laws.py) is `enclose(law, geometry, voltage_box, temperature, shift)`. For each relevant terminal it returns three intervals enclosing current **into** its node, charge and own charge slope. The current enclosure must hold jointly over the inputs. State-terminal charge is separable, depending only on that voltage and fixed parameters including references. The supplied model families select either constant slopes, or a diagonal nonlinear differential capacitance. No hidden input derivative is allowed. New laws must satisfy these conditions and the assembly assumptions in [physics.py](physics.py), including the gate-current rule. Dynamic gates have zero conduction current here. A source and drain both incident at one state contribute both terms. Intervals need not preserve correlations.

**Analytic model.** Use $\sigma=1$ for n and $-1$ for p. Write $x=\sigma D$, $y=\sigma S$, $g=\sigma(G+\delta)-0.30+0.0006(T-27)$. Put $u=[g-\min(x,y)]_+$, $d=|x-y|$, $e=\operatorname{sgn}(x-y)$. The physical drain-to-source current in mA is

$$I=\sigma\beta e H(u,d),\quad H=u\min(u,d),\quad
\beta=(W/L)\,(0.10\text{ for n},\,0.05\text{ for p}).$$

This is the [Sakurai–Newton](https://courses.ece.ucsb.edu/ECE125/125_W11Banerjee/Lectures/SAK90a.pdf) alpha-power law with exponent two and saturation voltage equal to overdrive, extended symmetrically. The coefficient and temperature law are illustrative. Bulk has no threshold effect. Inflow at D is $-I$, at S is $I$. With drawn width in metres the linear shunts are $c_D=c_S=200000W$ fF and $c_G=2c_D$. Each charge is $c_i(V_i-V_B)$, and the ideal DC body carries the return. Its slope in the state variable is $c_i$.

In cutoff both current partials vanish. In the active linear region $(H_u,H_d)=(d,u)$, in saturation $(2u,0)$. On open branches multiply these by $\sigma\beta e$, using $du=dg-d\min(x,y)$ and $dd=e(dx-dy)$, with $dg=\sigma(dG+d\delta)+0.0006\,dT$. The selected minimum contributes its own differential. Use incident one-sided formulas at seams. These are exact derivatives, with no smoothness claim at a kink. The implementation evaluates values and branch partials together. Voltage bounds need only monotonicity, not a choice of derivative at equality.

For fixed $g$, signed normalized drive increases weakly with $x$ and decreases weakly with $y$. Indeed it is the difference of the forward and exchanged positive branches, each a product of nonnegative factors monotone in the required direction. At fixed $x,y$, drive increases in $g$ when $x\ge y$ and decreases otherwise. Thus first choose the drain and source endpoints, then choose the gate endpoint according to that corner's orientation. Negative factors reverse intervals. [Drive.lean](proof/Drive.lean) proves this two-sided bound for the analytic law.

**Simulated table.** Evaluate the same $H$ on a square grid of pitch $h=0.02$ V. Interpolate affinely on triangles split along the increasing diagonal. Each coordinate slope on each triangle equals a horizontal or vertical edge slope, hence is nonnegative. The signed extension is continuous at zero drop. The same endpoint rule applies. For $u\le d$, interpolation of $u^2$ has error $h^2 a(1-a)$ with $a$ the fractional overdrive coordinate. For $u\ge d$, interpolation of $ud$ has error $h^2(\min(a,b)-ab)$, where $b$ is the fractional drop. A diagonal cell is split exactly on the branch line. Both errors are between zero and $h^2/4$ by the scalar inequality in `Drive.interpolation`. The checker widens both ways by $10^{-4}$ V² before scaling, including at knots. This contains the analytic model and many other selections. The simulator chooses a fixed random residual per device. See [data provenance](models/ORIGIN.md).

**Legacy model.** Only D may be dynamic. Fixed G, S, B and temperature make $dQ_D/dt=(\partial_D Q_D)\dot D$ almost everywhere under the published piecewise smooth law, assumed continuous and locally Lipschitz on the covered intervals with the stated slope bounds. At a voltage seam the corresponding voltage derivative is zero almost everywhere on the level set. Querying a union of the archived closed boxes gives a hull enclosing all three quantities. The absolute charge data are exposed for audit. The voltage proof uses the slope. There is no inference of slopes from sampled charges.

## Assembly and disturbances

Let $A=\partial z/\partial v$. Constant capacitors give the usual symmetric Laplacian plus positive diagonal shunts. Thus $A$ is positive definite, since its quadratic form is the sum of positive shunt squares and nonnegative difference squares. With nonlinear charges only diagonal shunts are accepted, and slope lower bounds are strictly positive after assembly. On the chart,

$$\dot v=J F+J u,\qquad J=A^{-1}.$$

[physics.py](physics.py) encloses $J$ by interval Gauss–Jordan elimination. At each pivot, division requires a strictly positive lower endpoint. Normalization makes that column's pivot exactly one, subtraction makes its other entries exactly zero, and interval arithmetic encloses all other entries by induction. The diagonal nonlinear case uses a whole-chart bound on $J$ for disturbance and a tighter face-specific reciprocal for drift. Linear shunts to fixed bodies introduce no time-dependent forcing. A resistor stamps $1000(V_1-V_2)/R$ mA out of terminal 1. Source extrema come from endpoints and all internal knots. For pulses it suffices to take the first occurrence of each knot after the slab start. Infinite tails include future knots.

For each state take $m_{ij}=\sup|J_{ij}|$ from the global enclosure, $U_i(t)=\sum_j m_{ij}\int_0^t |u_j|$ and $B_i^*$ at least $\sum_j m_{ij}B_j$, rounded **up** to $10^{-12}$ V. Put $r_i=B_i^*/W$ and

$$M_i(t)=\max_{0\le s\le t}\{U_i(t)-U_i(s)-r_i(t-s)\}.$$

The maximum exists by continuity. Choosing $s=t$ gives nonnegativity. Dividing a suffix into whole windows and one remainder gives $M_i\le B_i^*$. Retaining the old maximizing start gives $M_i(t)-M_i(s)\ge U_i(t)-U_i(s)-r_i(t-s)$. The increment is at most $U_i(t)-U_i(s)$ by considering whether the new maximizer precedes $s$. These bounds imply continuity and cancellation of even arbitrarily narrow allowed current pulses. The same memory serves both signs. No reset occurs. The argument follows an earlier unpublished proof by the same author. Its memory and first-crossing lemmas are adapted in [Core.lean](proof/Core.lean).

## Finite verification

For both signs $\eta=\pm1$ let $w_f=\eta v_i-k_f-M_i$. A certificate supplies integer µV endpoints for $k_f$ on a grid rebuilt from the phases, with linear interpolation between knots. At entry the interval covers the initial box and $M_i(0)=0$. Finite slabs share rows. On an infinite tail, allow a componentwise increase at entry, then constant levels.

In a slab with endpoint levels $a_f,b_f$ expressed here in V, every point with all $w_f\le\epsilon=10^{-6}$ V has

$$\eta v_i\le \max(a_f,b_f)+B_i^*+\epsilon.$$

For face $f$ with $w_f\ge0$ also $\eta v_i\ge\min(a_f,b_f)$. These inequalities give a single interval box for the face. Test the law domain on the whole collar box before restricting to any face. This prevents chart escape by continuity, as the zero-gap box is strictly inside that collar. For every face the required test is

$$a_f+\Delta\big(\sup \eta(JF)_i+r_i\big)\le b_f.$$

The supremum denotes an upper enclosure on the face box and whole time slab. For the stationary tail use $\Delta=1$ ps and equal endpoints. On any subinterval inside the collar with $w_f\ge0$, integrate the voltage balance, cancel the disturbance as above, and subtract the level increment. The test implies $w_f(t)\le w_f(s)$, including when the tested slope has equality.

If any gap becomes positive, choose a positive level at most that gap and at most $\epsilon$. Take the first time any face reaches this level, then the last zero of that face before the hit. Continuity and finiteness give both times. Throughout this final excursion the collar and face hypotheses hold. The integrated comparison contradicts positive growth. Induct over finite slabs, and truncate a stationary tail at arbitrary finite times. Simultaneous contacts need no tie-breaking rule.

Finally $\eta v_i\le k_f+B_i^*$. Check each strict readout at the ends of the intersection of its closed window with every closed slab. The bounds are affine there. Ordering uses the sum of two signed bounds. A constant tail needs only one check if the intersection is unbounded.

## Adverse evidence and formal boundary

An adverse certificate chooses one exact point in the original parameter and launch intervals, sets all disturbances to zero and carries a tube to one time inside an observation window. The checker demands strict slack on the **violating** side there. For the analytic model, the state vector field is continuous in time and locally Lipschitz in voltage, by the min, max and product formulas and fixed positive capacitance matrix. Thus a local solution exists. The checked tube is bounded on the finite prefix, so continuation reaches the observation. Global continuation also follows from $v^T A v/2$. Between dynamic nodes each channel or resistor contributes nonpositive power because current has the sign of the voltage difference. At a fixed or driven boundary a positive contribution requires that the state voltage on that branch lie between zero and the bounded pin. Then its magnitude is at most a constant times $1+\|v\|^2$ by the quadratic law. Independent currents are bounded. A Grönwall estimate prevents finite-time divergence. This is why the refutation is more than a failing search or a simulation. The ngspice trace is a separate numerical check of the same point.

[check.py](check.py) reconstructs the grid, ranges, assembly, coverage, transfers and readouts independently of `solve.py`. The parser and physics implementation are shared and trusted. [emit.py](emit.py) serializes comparisons $a+n/q\le b$, $q>0$, with $a,n,q,b$ integers. Strict readouts use cross multiplication and a unit gap. [Rows](proof/Rows.lean) and [Ledger](proof/Ledger.lean) check integer signs by kernel reduction. [Apply](proof/Apply.lean) instantiates the continuous theorem with that ledger under an explicit trace-to-row balance, entry and transfer hypothesis. In `Slab.balance` the scale $h$ is elapsed time divided by the row duration, including the one-ps reference on a stationary tail. Charge cancellation there uses voltage units scaled to µV.

### What Lean does not check

Five hypotheses of `applied` are established by this text and the Python program only: `balance` (each excursion obeys a listed row), the entry and transfer hypotheses for the physical gaps, continuity of the gaps, the charge window of `Budget`, and the identity of a listed row with a face of this circuit. `Slab.cont` and `Budget.cont` ask for continuity on the whole real line, so extend each function by its end values outside its slab. `Drive.box` covers the analytic law. The endpoint rule for the table and the archived intervals of `legacy` have no Lean counterpart. `validated` speaks of the ten certificates in `Ledger.lean`. A new certificate has no Lean check until `emit.py` is run on it.

Lean checks the conditional real comparison, memory bounds and continuity, induction, scalar readout, analytic endpoint rule, normalized interpolation inequality and the emitted integer arithmetic. The parser, export and matching of rows to physical inequalities, interval evaluations and inversion, absolute continuity, model provenance, existence argument and simulator are outside Lean. The program checks positive-width denominators, timing, domain and file binding separately. There is no theorem equating SPICE syntax or silicon to these models. All printed dependencies lie in `propext`, `Classical.choice` and `Quot.sound`. No proof holes or native evaluator axioms are used.
