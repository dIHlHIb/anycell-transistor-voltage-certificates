* five states, coupled capacitors, current pulse, and resistor chain
Vrail v 0 1
I1 0 a PULSE(0 50u 1p 1p 1p 3p 10p)
I2 e 0 PWL(0 0 2p 20u 8p 0)
R0 v a 5k
Rab a b 2k
Rbc b c 2k
Rcd c d 2k
Rde d e 2k
R5 e 0 5k
Ca 0 a 8f
Cb b 0 8f
Cc c 0 8f
Cd d 0 8f
Ce e 0 8f
Cae a e 1f
.end
