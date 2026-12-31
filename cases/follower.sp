* source follower settling into a resistive load
Vdd v 0 1
Vin i 0 PWL(0 .4 5p .95)
Rin i g 1500
Cg g 0 3f
M1 v g o 0 n w=1u l=100n
Rload o 0 10k
Co o 0 6f
.end
