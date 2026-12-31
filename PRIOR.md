# What already exists

Nothing here is claimed as first. Deciding claims about transistor circuits with SPICE-level differential equations, starting from a netlist, and doing it with intervals are all older. The search covered analog circuit reachability, interval transistor tables, robustness under parameter variation and continuous barrier proofs. No priority claim.

* [Yan et al., Verifying an Arbiter Circuit](https://www.researchgate.net/publication/220884334_Verifying_an_Arbiter_Circuit) already use tabulated transistor models. [Faster projection methods](https://www.cecs.uci.edu/~papers/aspdac08/pdf/p410_5A-3.pdf) address the cost of high-dimensional circuit reachability. [Song et al.](https://mason.gmu.edu/~spudukot/Files/TCAD14.pdf) treat SRAM dynamic stability and variation.
* [Prajna and Jadbabaie](https://web.mit.edu/~jadbabai/www/papers/hscc04_2.pdf) give hybrid barrier certificates. [Network Calculus](https://leboudec.github.io/netcal/latex/netCalBook.pdf) covers backlog. An earlier unpublished proof by the same author supplies the signed moving barriers, positive collar, sliding-budget memory and first-exit argument.
* The 45 nm comparison law is the [published device law](https://github.com/dIHlHIb/voltage-time-comparator-certificate/blob/main/METHOD.md). Our other analytic model specializes [Sakurai and Newton 1990, eqs. 2–4](https://courses.ece.ucsb.edu/ECE125/125_W11Banerjee/Lectures/SAK90a.pdf) to alpha two, with our own parameters, temperature shift, exchange symmetry and external linear charges.

* COHO is the closest relative. [Yan and Greenstreet, Circuit Level Verification of a High-Speed Toggle, FMCAD 2007](https://cs.utexas.edu/~hunt/FMCAD/2007/presentations/fmcad07-yan-greenstree-talk.pdf) verify a toggle circuit by reachability on SPICE-level models.
* From netlists to hybrid automata: [Lee, Althoff and others](https://mediatum.ub.tum.de/doc/1280420/document.pdf) generate hybrid models from nonlinear analog netlists for reachability, and [Tarraf and Hedrich](https://www.em.cs.uni-frankfurt.de/fileadmin/em_files/Paper/2018/TaHe18a.pdf) abstract transistor circuits to hybrid automata. Known to us from abstracts only.
* Intervals: [Akhter, Reiher and Greenstreet, DATE 2019](https://past.date-conference.com/proceedings-archive/2019/html/0959.html) find all DC operating points of CMOS circuits by interval arithmetic. That covers equilibria, not transients.
* Theorem provers: [MetiTarski on analog designs](https://www.cl.cam.ac.uk/~lp15/papers/Arith/fmcad2009.pdf) proves inequalities on closed-form solutions. [Qian and Platzer](https://arxiv.org/abs/2611.25303) give a proof format and a Lean 4 checker for reachability of polynomial differential equations, a far more general class than the one here.

## Topology sources

The circuits below are drawn from the indicated diagrams. These are new instantiations of the topologies. Dimensions, drive waveforms, loads, ranges and questions are ours. There is no claim to reproduce paper timing or to have tested an untouched foundry deck.

* level — conventional differential core of [IEICE Electronics Express 22, 20250064, Fig. 1(b)](https://globals.ieice.org/en_publications/elex/10.1587/elex.22.20250064/_pdf). External complementary low-voltage drive.
* latch — [Harris & Harris, Digital Design and Computer Architecture, ch. 3, bistable element](https://pages.hmc.edu/harris/class/e85/old/fall07/DDCA_Ch3.pdf#page=2). Cross-coupled CMOS storage core in hold.
* mux — [Harris, CMOS VLSI Design, Transmission Gate Mux](https://pages.hmc.edu/harris/class/e190at/lect1.pdf#page=27) with the [inverting receiver](https://pages.hmc.edu/harris/class/e158/04/lect16.pdf#page=3).
* keeper — [Weste & Harris, CMOS VLSI Design 4e, lecture 10, slide 20](https://pages.hmc.edu/harris/cmosvlsi/4e/lect/lect10.pdf#page=20), feedback keeper and inverter, one-input footless evaluation.
* follower — [common drain with input resistance and load](https://people.eecs.berkeley.edu/~boser/courses/105/lectures/L13.pdf#page=4), resistor bias and explicit input and output capacitances. See also [Sedra & Smith, table 4.4](https://web.ece.ucsb.edu/yuegroup/Teaching/ECE2C/Lectures/S%26STables4.1-4.5n6.3.pdf#page=7).
* sram — [Harris, Static RAM, six-transistor cell](https://pages.hmc.edu/harris/class/e158/01/lect11.pdf#page=7), read with both bit lines clamped high. Drawn widths 0.8/1.6/0.4 µm (pull-up/pull-down/access), length 0.1 µm.

The contribution here is an implementation experiment. It replaces a full Cartesian voltage grid with interval evaluations on moving face boxes, and reuses containment at a selected point to validate a counterexample. There is a common parser, search and decision procedure for all six. This is not a new general reachability theorem.
