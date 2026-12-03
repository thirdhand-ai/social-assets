def pluck(freq,dur=0.6,bright=1.0):
    n=int(dur*SR); t=np.arange(n)/SR
    x=sum(a*np.sin(2*np.pi*freq*h*t) for h,a in ((1,1),(2,.4*bright),(3,.15*bright),(4,.06*bright)))
    return x*np.exp(-t*4.5)*np.minimum(1,t*500)
def vibes(freq,dur=1.0):
    n=int(dur*SR); t=np.arange(n)/SR
    x=(np.sin(2*np.pi*freq*t)+0.18*np.sin(2*np.pi*freq*4*t)*np.exp(-t*8))*(1+0.12*np.sin(2*np.pi*5.5*t))
    return x*np.exp(-t*2.2)*np.minimum(1,t*300)
def hat(L=0.05):
    n=int(L*SR); t=np.arange(n)/SR; x=rng.standard_normal(n); x=x-np.convolve(x,np.ones(6)/6,'same'); return x*np.exp(-t*80)
def bell(at,g=0.25,f0=1568):
    n=int(1.6*SR); t=np.arange(n)/SR; x=(np.sin(2*np.pi*f0*t)+0.4*np.sin(2*np.pi*f0*2.01*t)*np.exp(-t*3))*np.exp(-t*3.2)*np.minimum(1,t*400); add(x,at,g)
