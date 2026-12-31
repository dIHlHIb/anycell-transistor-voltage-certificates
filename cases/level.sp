* differential low to high level shifter
.param wn=3u
Vdd h 0 1
Vin in 0 PWL(0 0 4p .75)
Vbar ib 0 PWL(0 .75 4p 0)
Mn1 x in 0 0 n w={wn} l=100n
Mn2 y ib 0 0 n w={wn} l=100n
Mp1 x y h h p w=800n l=100n
Mp2 y x h h p w=800n l=100n
Cx x 0 6f
Cy y 0 6f
.end
