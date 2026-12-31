* bistable storage core
.param nsize=800n psize=1.6u
.subckt inv a b vss vdd
Mn b a vss vss n w={nsize} l=100n
Mp b a vdd vdd p w={psize} l=100n
.ends inv
Vdd v 0 DC 1
Xa q qb 0 v inv
Xb qb q 0 v inv
C1 q 0 5f
C2 qb 0 5f
.end
