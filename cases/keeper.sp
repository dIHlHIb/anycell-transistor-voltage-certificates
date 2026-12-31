* footless domino stage, dynamic node x, feedback from y
Vdd v 0 1
Vclk clk 0 PWL(0 0 2p 1)
Vdata a 0 PWL(0 0 3p 0 5p 1)
Mpre x clk v v p w=2u l=100n
Meval x a 0 0 n w=1u l=100n
Mkeep x y v v p w=500n l=100n
Min y x 0 0 n w=1u l=100n
Mip y x v v p w=2u l=100n
Cx x 0 8f
Cy y 0 5f
.end
