* 2:1 transmission gate mux with restoring receiver
Vdd v 0 1
Vs s 0 PULSE(0 1 2p 4p 4p 95p 200p)
Vsb sb 0 PULSE(1 0 2p 4p 4p 95p 200p)
.subckt tg d a b y h
Mn y a d 0 n w=800n l=100n
Mp y b d h p w=1.6u l=100n
.ends tg
X0 0 sb s y v tg
X1 v s sb y v tg
Mn z y 0 0 n w=800n l=100n
Mp z y v v p w=1.6u l=100n
Cy y 0 5f
Cz z 0 6f
.end
