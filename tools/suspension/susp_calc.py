import numpy as np, math
R_T=250.0
def circ(c0,r0,c1,r1,near):
    d=np.linalg.norm(c1-c0)
    if d>r0+r1 or d<abs(r0-r1): return None
    a=(r0**2-r1**2+d**2)/(2*d); h=math.sqrt(max(r0**2-a*a,0))
    u=(c1-c0)/d; p=c0+a*u; n=np.array([-u[1],u[0]])
    c=[p+h*n,p-h*n]
    return min(c,key=lambda q:np.linalg.norm(q-near))
def pose(PL,PU,BL0,BU0,WC0,phi):
    PL,PU,BL0,BU0,WC0=map(np.array,(PL,PU,BL0,BU0,WC0,))
    LL=np.linalg.norm(BL0-PL);LU=np.linalg.norm(BU0-PU);D=np.linalg.norm(BU0-BL0)
    BL=PL+LL*np.array([math.cos(phi),math.sin(phi)])
    BU=circ(PU,LU,BL,D,BU0)
    if BU is None: return None
    a0=math.atan2(*(BU0-BL0)[::-1]); a1=math.atan2(*(BU-BL)[::-1]); th=a1-a0
    c,s=math.cos(th),math.sin(th); Rm=np.array([[c,-s],[s,c]])
    return BL,BU,BL+Rm@(WC0-BL0),th
def at_dy(PL,PU,BL0,BU0,WC0,dy):
    phi0=math.atan2(*(np.array(BL0)-np.array(PL))[::-1])
    lo,hi=-0.45,0.45
    f=lambda p: (lambda r: None if r is None else r[2][1]-WC0[1]-dy)(pose(PL,PU,BL0,BU0,WC0,phi0+p))
    ps=np.linspace(lo,hi,901); v=[f(p) for p in ps]
    for i in range(len(ps)-1):
        if v[i] is not None and v[i+1] is not None and v[i]*v[i+1]<=0:
            a,b=ps[i],ps[i+1]
            for _ in range(50):
                m=(a+b)/2; fm=f(m)
                if fm is None: break
                if f(a)*fm<=0: b=m
                else: a=m
            return pose(PL,PU,BL0,BU0,WC0,phi0+(a+b)/2)
    return None
def geom(PL,PU,BL0,BU0,WC0,gy=-135.0):
    a=np.array(BL0)-np.array(PL); b=np.array(BU0)-np.array(PU)
    M=np.array([a,-b]).T
    if abs(np.linalg.det(M))<1e-9: return None,None,1e9
    t=np.linalg.solve(M,np.array(PU)-np.array(PL)); IC=np.array(PL)+t[0]*a
    CP=np.array([WC0[0],gy]); s=(0-CP[0])/(IC[0]-CP[0]); RC=CP[1]+s*(IC[1]-CP[1])-gy
    return IC,RC,IC[0]-WC0[0]
def analyse(name,PL,PU,BL0,BU0,WC0,f_sh,T,verbose=True):
    IC,RC,F=geom(PL,PU,BL0,BU0,WC0)
    if RC is None: return None
    PLn,BL0n=np.array(PL),np.array(BL0)
    S0=PLn+f_sh*(BL0n-PLn); L0=np.linalg.norm(S0-np.array(T))
    out={}
    for dy in (-25,-12.5,0,12.5,25):
        r=at_dy(PL,PU,BL0,BU0,WC0,dy)
        if r is None: out[dy]=None; continue
        BL,BU,WC,th=r
        Sl=PLn+f_sh*(BL-PLn); Ls=np.linalg.norm(Sl-np.array(T))
        cp=WC+R_T*np.array([math.sin(th),-math.cos(th)])
        out[dy]=(-math.degrees(th),cp[0]-WC0[0],Ls-L0,math.degrees(math.atan2(*(BL-PLn)[::-1])))
    if verbose:
        print(f"\n== {name} ==  alt kol {np.linalg.norm(BL0n-PLn):.0f} mm, ust kol {np.linalg.norm(np.array(BU0)-np.array(PU)):.0f} mm")
        print(f"IC=({IC[0]:.0f},{IC[1]:.0f}) FVSA={F:.0f} mm  RC yuksekligi={RC:.0f} mm  coilover boy={L0:.0f} mm aci={math.degrees(math.atan2(abs(S0[0]-T[0]),abs(S0[1]-T[1]))):.1f} deg")
        print(" bump   kamber   temas_z   amort_dL   alt_kol_aci")
        for k,v in out.items():
            print(" %+5.1f  %+6.2f  %+6.2f   %+6.2f   %+5.1f"%((k,)+v) if v else f" {k} cozum yok")
    if any(v is None for v in out.values()): return None
    mr_b=abs(out[25][2]-out[0][2])/25; mr_d=abs(out[0][2]-out[-25][2])/25
    gain=out[25][0]-out[0][0]; gain_d=out[0][0]-out[-25][0]
    if verbose: print(f"MR bump {mr_b:.2f}  MR droop {mr_d:.2f}  (ilerleme %{(mr_b/mr_d-1)*100:+.0f}); kamber kazanci +25: {gain:+.2f}  -25: {gain_d:+.2f} deg ; temas kayma +25 {out[25][1]:+.1f} mm")
    return dict(RC=RC,F=F,mr=(mr_b+mr_d)/2,gain=gain,scrub=out[25][1],L0=L0,mr_b=mr_b,mr_d=mr_d)

# ===================== JSON arayuzu (v2) =====================
import json, sys, hashlib

def _mid(a,b): return [(a[i]+b[i])/2 for i in range(3)]
def _yz(p): return (p[2],p[1])   # (z,y)

def axle_2d(ax, warn):
    """3B hardpoint -> on gorunus (z,y). A-kol: on/arka pivot ayni (z,y) olmali."""
    lo,up=ax['lower_arm'],ax['upper_arm']
    for nm,a in (('alt',lo),('ust',up)):
        d=max(abs(a['pivot_fore'][1]-a['pivot_aft'][1]),abs(a['pivot_fore'][2]-a['pivot_aft'][2]))
        if d>1.0: warn.append(f"{nm} kol on/arka pivot (z,y) farkli ({d:.1f} mm): 2B model eksen ortalamasi kullanir, yan gorunus (anti-dive) hesaba katilmaz")
    PL=_yz(_mid(lo['pivot_fore'],lo['pivot_aft'])); PU=_yz(_mid(up['pivot_fore'],up['pivot_aft']))
    return PL,PU,_yz(lo['outer']),_yz(up['outer']),_yz(ax['wheel_center'])

def run(path):
    J=json.load(open(path)); V=J['vehicle']; warn=[]; out={'input_sha1':hashlib.sha1(open(path,'rb').read()).hexdigest()[:12],'version':J['version']}
    global R_T; R_T=V['tyre_R']
    g=9.81; m=V['mass_total_kg']
    shares={'front':V['front_weight_share'],'rear':1-V['front_weight_share']}
    out['axles']={}
    for name in ('front','rear'):
        ax=J[name]; PL,PU,BL0,BU0,WC0=axle_2d(ax,warn)
        cv=ax['coilover']; f=cv['lower']['fraction']; T=_yz(cv['upper'])
        r=analyse(name,PL,PU,BL0,BU0,WC0,f,T,verbose=False)
        if r is None: warn.append(name+": kinematik cozum yok"); continue
        IC,RC,F=geom(PL,PU,BL0,BU0,WC0,V['ground_y'])
        PLn=np.array(PL); S0=PLn+f*(np.array(BL0)-PLn); L0=float(np.linalg.norm(S0-np.array(T)))
        d={}
        for dy in (-V['wheel_travel']['droop'],V['wheel_travel']['bump']):
            b=at_dy(PL,PU,BL0,BU0,WC0,dy); d[dy]=float(np.linalg.norm(PLn+f*(b[0]-PLn)-np.array(T))-L0)
        need=max(d.values())-min(d.values())
        ms=m*shares[name]/2-V['unsprung_kg'][name]
        k=(2*math.pi*V['ride_freq_Hz'][name])**2*ms/1000; Kt=V['Kt_N_per_mm']; Kw=k*Kt/(Kt-k)
        MR=r['mr']; Ks=Kw/MR**2
        c=lambda z: z*2*math.sqrt(Kw*1000*ms)/MR**2
        out['axles'][name]={
          'IC_zy':[round(float(IC[0]),1),round(float(IC[1]),1)],'roll_center_mm':round(float(RC),1),
          'camber_gain_deg_per_25':round(r['gain'],2),'scrub_mm_at_+25':round(r['scrub'],2),
          'MR':round(MR,3),'MR_bump':round(r['mr_b'],3),'MR_droop':round(r['mr_d'],3),
          'coilover_len_mm':round(L0,1),'shock_travel_needed_mm':round(need,1),
          'sprung_kg':round(ms,1),'wheel_load_N':round(m*g*shares[name]/2,0),
          'Kw_N_per_mm':round(Kw,2),'Ks_N_per_mm':round(Ks,2),'Ks_lb_per_in':round(Ks*5.711,0),
          'c_low_Ns_per_m':round(c(V['zeta']['low']),0),'c_high_Ns_per_m':round(c(V['zeta']['high']),0)}
        if need>cv['stroke_min']: warn.append(f"{name}: gereken strok {need:.1f} > stroke_min {cv['stroke_min']}")
    # direksiyon
    L=V['wheelbase']; t=V['track_front']; Rt=V['turning']['R_target_m']*1000
    if V['turning']['measure']=='kenar': Rt-=V['tyre_W']/2
    do=math.asin(L/Rt); di=math.atan(1/(1/math.tan(do)-t/L))
    out['steering']={'outer_deg':round(math.degrees(do),2),'inner_deg':round(math.degrees(di),2),'stop_inner_deg':V['turning']['stop_inner_deg']}
    if math.degrees(di)>V['turning']['stop_inner_deg']: warn.append('gereken ic aci stoper acisini asiyor')
    if abs(V['x_rear']-V['x_front']-L)>0.5: warn.append('wheelbase != x_rear-x_front')
    out['warnings']=warn
    return out

if __name__=='__main__':
    p=sys.argv[1] if len(sys.argv)>1 else 'hardpoints.json'
    res=run(p); json.dump(res,open('susp_results.json','w'),indent=1,ensure_ascii=False)
    print(json.dumps(res,indent=1,ensure_ascii=False))
