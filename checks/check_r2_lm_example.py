# Run from the repository root: python checks/check_r2_lm_example.py
c=1.0
for j in range(60):
    c/=(1+2.0**-(j+1))
print('limit of chi_k',c)
x=1.0; ok=True
for k in range(40):
    mu=2.0**(k+1); s=-x/(1+mu)
    Dlin=x*x-(x+s)**2
    Estat=x*x/(1+mu); Emu=mu*s*s
    actual=(x*x-(x+s)**2)/2
    ok=ok and Dlin>=max(Estat,Emu)-1e-15 and abs(actual-Dlin/2)<1e-12
    x=x+s
print('contract inequalities hold for 40 steps:',ok,' chi_40 =',abs(x))
