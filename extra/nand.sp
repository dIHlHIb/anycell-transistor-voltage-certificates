* two-input NAND, last input rising
Vdd v 0 1
Va a 0 PWL(0 0 4p 1)
Vb b 0 1
Mp1 y a v v p W=1.2u L=100n
Mp2 y b v v p W=1.2u L=100n
Mn1 y a s 0 n W=1.2u L=100n
Mn2 s b 0 0 n W=1.2u L=100n
Cs s 0 3f
Cy y 0 6f
.end
