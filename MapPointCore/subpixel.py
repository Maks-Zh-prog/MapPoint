"""Subpixel edge refinement from antialiasing coverage."""
import numpy as np

MIN_CONTRAST_SQ=36.0
MAX_SHIFT=0.5
MAX_PLATEAU_REACH=12
PLATEAU_EPS_SQ=16.0
SMOOTH_RADIUS=2
FIGHT_MAGNITUDE_MIN=0.25
OSCILLATION_MIN=1
CORNER_RUN_MIN=4


def find_plateau(data, labels, match, x0, y0, dx, dy):
    """Walk outward until colour stabilizes, the region changes, or the image ends."""
    h,w=labels.shape
    prev=(y0,x0)
    for step in range(1,MAX_PLATEAU_REACH+1):
        x,y=x0+dx*step,y0+dy*step
        if not (0<=x<w and 0<=y<h) or labels[y,x]!=match:
            break
        cur=(y,x)
        delta=data[cur].astype(np.int32)-data[prev].astype(np.int32)
        prev=cur
        if int(np.dot(delta,delta))<=PLATEAU_EPS_SQ:
            break
    return prev


def corner_cuts(tx,ty,wrap):
    """Mark direction changes where both adjoining tangent runs are at least four steps."""
    n=len(tx)
    cut=np.zeros(n if wrap else n+1,dtype=np.uint8)
    if n==0: return cut
    run_id=np.zeros(n,dtype=np.int32); lengths=[]; start=0; rid=0
    for i in range(1,n):
        if tx[i]!=tx[i-1] or ty[i]!=ty[i-1]:
            run_id[start:i]=rid; lengths.append(i-start); rid+=1; start=i
    run_id[start:n]=rid; lengths.append(n-start)
    if wrap and len(lengths)>1 and tx[0]==tx[-1] and ty[0]==ty[-1]:
        first,last=int(run_id[0]),int(run_id[-1])
        lengths[first]+=lengths[last]
        run_id[run_id==last]=first
    for v in range(0 if wrap else 1,n):
        prev=(v-1)%n; a,b=int(run_id[prev]),int(run_id[v])
        if a!=b and lengths[a]>=CORNER_RUN_MIN and lengths[b]>=CORNER_RUN_MIN:
            cut[v]=1
    return cut


def smooth_vertex_displacements(dx,dy,valid,cut,wrap):
    """Apply a gated five-vertex median to noisy 2D offsets without crossing corners."""
    n=len(dx); ox=np.zeros(n); oy=np.zeros(n)
    def idx(raw):
        if wrap: return raw%n
        return raw if 0<=raw<n else None
    for i in range(n):
        if not valid[i]: continue
        wx=[]; wy=[]
        for r in range(SMOOTH_RADIUS,0,-1):
            j=idx(i-r)
            if j is None: continue
            if any(idx(i-b) is not None and cut[idx(i-b)] for b in range(r)): continue
            if valid[j]: wx.append(float(dx[j])); wy.append(float(dy[j]))
        wx.append(float(dx[i])); wy.append(float(dy[i]))
        for r in range(1,SMOOTH_RADIUS+1):
            j=idx(i+r)
            if j is None: continue
            if any(idx(i+b) is not None and cut[idx(i+b)] for b in range(1,r+1)): continue
            if valid[j]: wx.append(float(dx[j])); wy.append(float(dy[j]))
        changes=0
        for k in range(1,len(wx)):
            ma=abs(wx[k-1])+abs(wy[k-1]); mb=abs(wx[k])+abs(wy[k])
            if ma>=FIGHT_MAGNITUDE_MIN and mb>=FIGHT_MAGNITUDE_MIN and wx[k-1]*wx[k]+wy[k-1]*wy[k]<0:
                changes+=1
        if changes>=OSCILLATION_MIN:
            ox[i]=float(np.median(wx)); oy[i]=float(np.median(wy))
        else:
            ox[i]=dx[i]; oy[i]=dy[i]
    return ox,oy


def combine_axes(sum_x,sum_y,hits_x,hits_y,sat_x,sat_y):
    """Combine independent X/Y measurements using Vecline's saturation rules."""
    if hits_x>0 and hits_y==0: return sum_x/hits_x,0.0
    if hits_y>0 and hits_x==0: return 0.0,sum_y/hits_y
    if sat_x and not sat_y: return 0.0,sum_y/hits_y
    if sat_y and not sat_x: return sum_x/hits_x,0.0
    return sum_x/(hits_x+hits_y),sum_y/(hits_x+hits_y)


def _densify(points,closed):
    """Expand axis-aligned contour segments to unit lattice steps."""
    p=np.asarray(points,dtype=np.float64).reshape(-1,2)
    if len(p)<2: return p.copy()
    out=[]; edge_count=len(p) if closed else len(p)-1
    for i in range(edge_count):
        a,b=p[i],p[(i+1)%len(p)]
        steps=int(round(abs(b[0]-a[0])+abs(b[1]-a[1])))
        sx,sy=np.sign(b-a)
        for k in range(steps): out.append((a[0]+sx*k,a[1]+sy*k))
    if not closed: out.append(tuple(p[-1]))
    return np.asarray(out,dtype=np.float64).reshape(-1,2)


def _refine(points,image,labels,cls,closed,pin_ends=False):
    """Shared coverage projection for a closed class contour or open component arc."""
    src=np.asarray(image,dtype=np.uint8); lab=np.asarray(labels)
    if src.ndim!=3 or src.shape[2]!=4 or lab.shape!=src.shape[:2]:
        raise ValueError("image must be HxWx4 RGBA and labels must match HxW")
    v=_densify(points,closed); n=len(v)
    if n<(3 if closed else 2): return (v.reshape(-1),0,n)
    steps=n if closed else n-1
    tx=np.zeros(steps,dtype=np.int8); ty=np.zeros(steps,dtype=np.int8)
    for i in range(steps):
        j=(i+1)%n; tx[i],ty[i]=np.sign(v[j]-v[i]).astype(np.int8)
    cuts=corner_cuts(tx,ty,closed)
    sx=np.zeros(n); sy=np.zeros(n)
    hx=np.zeros(n,dtype=np.uint8); hy=np.zeros(n,dtype=np.uint8)
    satx=np.zeros(n,dtype=np.uint8); saty=np.zeros(n,dtype=np.uint8)
    h,w=lab.shape
    for i in range(steps):
        j=(i+1)%n; ax,ay=v[i]; bx,by=v[j]
        if by==ay:
            x=int(min(ax,bx)); p1=(int(ay)-1,x); p2=(int(ay),x)
        else:
            y=int(min(ay,by)); p1=(y,int(ax)-1); p2=(y,int(ax))
        def inside(p):
            yy,xx=p
            return 0<=xx<w and 0<=yy<h and lab[yy,xx]==cls
        in1,in2=inside(p1),inside(p2)
        if in1==in2: continue
        iy,ix=p1 if in1 else p2; oy,ox=p2 if in1 else p1
        if not (0<=ox<w and 0<=oy<h): continue
        nx,ny=ox-ix,oy-iy
        out_cls=lab[oy,ox]
        a=find_plateau(src,lab,cls,ix,iy,-nx,-ny)
        b=find_plateau(src,lab,out_cls,ox,oy,nx,ny)
        A=src[a].astype(np.float64); B=src[b].astype(np.float64); ab=A-B
        contrast=float(np.dot(ab,ab))
        if contrast<MIN_CONTRAST_SQ: continue
        def project(pixel):
            return float(np.clip(np.dot(src[pixel].astype(np.float64)-B,ab)/contrast,0,1))
        raw=project((iy,ix))+project((oy,ox))-1.0
        d=float(np.clip(raw,-MAX_SHIFT,MAX_SHIFT))
        if d==0: continue
        saturated=raw>=MAX_SHIFT or raw<=-MAX_SHIFT
        if nx:
            sx[i]+=d*nx; sx[j]+=d*nx; hx[i]+=1; hx[j]+=1
            if saturated: satx[i]=satx[j]=1
        else:
            sy[i]+=d*ny; sy[j]+=d*ny; hy[i]+=1; hy[j]+=1
            if saturated: saty[i]=saty[j]=1
    rawx=np.zeros(n); rawy=np.zeros(n); valid=np.zeros(n,dtype=np.uint8)
    first,last=(1,n-1) if pin_ends else (0,n)
    for i in range(first,last):
        if hx[i] or hy[i]:
            valid[i]=1
            rawx[i],rawy[i]=combine_axes(sx[i],sy[i],int(hx[i]),int(hy[i]),bool(satx[i]),bool(saty[i]))
    dx,dy=smooth_vertex_displacements(rawx,rawy,valid,cuts,closed)
    out=v.copy(); moved=0
    for i in range(n):
        if pin_ends and (i==0 or i==n-1): continue
        out[i,0]+=dx[i]; out[i,1]+=dy[i]
        if dx[i]!=0 or dy[i]!=0: moved+=1
    return out.reshape(-1),moved,n


def refine_loop(points,image,classes,cls):
    """Refine a closed loop; labels are palette classes, as in Vecline refineLoop."""
    return _refine(points,image,classes,cls,True,False)


def refine_open_arc(points,image,component_labels,cls):
    """Refine an open shared arc; labels are component IDs and endpoints remain pinned."""
    return _refine(points,image,component_labels,cls,False,True)
