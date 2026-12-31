* common-source stage, resistor load, step at the gate through 1k
Vdd v 0 1
Vin i 0 PWL(0 0.45 5p 0.55)
Rg i g 1k
M1 d g 0 0 n W=2u L=100n
Rd v d 10k
Cg g 0 2f
Cd d 0 5f
.end
