* 6T read disturb with stiff precharged lines
Vdd v 0 1
Vwl wl 0 PWL(0 0 5p 1)
Maq q wl v 0 n w=400n l=100n
Mab qb wl v 0 n w=400n l=100n
Mnq q qb 0 0 n w=1.6u l=100n
Mnb qb q 0 0 n w=1.6u l=100n
Mpq q qb v v p w=800n l=100n
Mpb qb q v v p w=800n l=100n
Cq q 0 4f
Cb qb 0 4f
.end
