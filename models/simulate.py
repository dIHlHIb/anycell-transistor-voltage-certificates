"""Exact steady-state simulation on a 20 mV grid. Output in (20 mV)^2."""
from fractions import Fraction as Q

def dc(u, d):
    return u*u if d>=u else d*u

if __name__=='__main__':
    for j in range(101):
        print(' '.join(str(dc(Q(j,50),Q(k,50))*2500) for k in range(101)))
