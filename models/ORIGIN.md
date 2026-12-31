# Device data and provenance

## Legacy

This is a restricted query adapter to the real 45 nm comparison law in the [published comparator](https://github.com/dIHlHIb/voltage-time-comparator-certificate/blob/main/METHOD.md). Read the [upstream reproduction notes](https://github.com/dIHlHIb/voltage-time-comparator-certificate/blob/main/README.md) for its card and source procedure. Its authors define the comparison by specific expressions with selected values from [UMN 45 nm PTM HP bulk](https://mec.umn.edu/ptm/). The published [hold derivation](https://github.com/dIHlHIb/sram-hold-charge-certificate/blob/main/PROOF.md) identifies the BSIM4 4.8 background. There is no vendor card, extracted parameter deck, BSIM code or simulator library here.

SHA-256 pins from the upstream [device directory](https://github.com/dIHlHIb/voltage-time-comparator-certificate/tree/main/device) and [pin checker](https://github.com/dIHlHIb/voltage-time-comparator-certificate/blob/main/pins.py) follow. The six source hashes were compared with a local snapshot. The card digest is the published requirement. The author did not open the card or regenerate the interval proof. A later review compared the stored boxes with ngspice, see below.

```text
c9ed2e513523c57a76912a35b2860cb85e4aaa3402b69757d84efa9cc2fb8410  45 nm PTM HP
7fba2d9c3ba8c7c75e9b3bda0c324df0f4229148850f16f0d209ec50f9ccf402  card.cpp
7375a091bb0b8c6cf3cdd49366763ffab51ae9bae5347dec50faa56aa9ddd2e8  clip.h
8abf1b29367bd355852c3b0666c4ea5452bb084f971628b4352427853a204dbe  device.h
aeaea7115f7fe68d2779ca42ce5661b41009d39e3b8892d767f815d1d08b3d60  interval.h
16d6d3758c09c94b242c169624983fd4ece62d374ba50e3a0f07bbccaba68e30  jet.hpp
694215a73b1152525b3556b1a443742ce05a2d73fbf4de7fbf0d5b3ea413c6a4  law.hpp
3a72f9b6b2ee586c2e53a8b468bd8d669faa9727296d37177af3c3841798a71a  device.cpp of the predecessor (unpublished)
3b3c674c2f7c005abce20143f2c96c568f1cad5562d6b5daecb108271a2a40b4  its result file (unpublished)
d8bbcce2806fe820c0c570dc5f4e54aba5dba942d02a465f8659a02bb9382c81  legacy.json
```

The only imported device data are 1,120 drain enclosures. To derive the data from that last predecessor result, take `[[k,v[:3]] for k,v in data["bounds"]]` and serialize with Python `json.dumps(...,separators=(',',':'))` without a final newline. Each key gives p flag, supply, closed drain endpoints and offset-adjusted gate endpoints in mV. Each value gives three outward closed pairs in billionths of fC, mA into the drain and fF of own charge slope. There are 280 five-mV drain intervals for each of two polarities and two gate bands. A query takes a hull over whole cells. At exact shared endpoints either closed cell suffices. Pinning protects the input identity. Coverage and correctness of the original interval calculations remain hypotheses.

### Comparison with the card in ngspice

A later review ran the card (digest above) in ngspice-47 with the published geometry: 1 µm by 45 nm, drain and source areas 0.10 and 0.11 µm², perimeters 1.3 and 1.2 µm, 27 °C. The drain current lay inside the stored interval at all 6,732 bias points (both polarities, both gate bands at three gate voltages each, 2.5 mV drain steps). The small-signal drain capacitance at 1 MHz lay outside the stored slope interval at 463 of 3,360 points, all in the on-state bands, by at most 0.35%. The comparison law makes no claim to equal a simulator, and this shows by how much it differs. Neither the card nor its values are reproduced here.

## Simulated DC table

[simulate.py](simulate.py) runs the steady-state alpha current model in exact rational arithmetic on a 101 by 101 grid. This is a controlled simulated table with a computable interpolation error, using the same physics as the analytic example. There is no independent calibration or measurement. Dimensionless entries in [dc.txt](dc.txt) are divided by 2500 to obtain the normalized current factor in V². Row is nonnegative overdrive, column is nonnegative drain drop, both from zero to 2 V in 20 mV increments. SHA-256 is `a1904813f0f812484c3a48fc4189848fb22fc94f520d27c0d7c3655b1724b733`.

Allow ±0.0001 V² times the device coefficient in mA/V² everywhere, independently per device at every time. The terminal charge is the stated linear charge, error zero. [The proof](../PROOF.md) bounds the interpolation error and gives the derivatives. A replacement measured table needs its own uniform error and charge hypotheses, domain and monotonicity checks. Editing data alone triggers rejection.
