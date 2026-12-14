# Region-aware weight transfer: arm vertices only take weights from today's man's arm, body from his body.
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, glbio, json
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags
src_npz,mesh_glb,S,out=sys.argv[1],sys.argv[2],float(sys.argv[3]),sys.argv[4]
W=os.environ.get('W7_WORK','/home/claude/work/').rstrip('/')+'/'
fit=np.load(W+'fit.npz')
# regions need the A-pose (fitted long-arm) joints the mesh is in; IBMnew is the rig-length pose (session 29 fix)
B=fit['Abind'] if 'Abind' in fit.files else np.linalg.inv(fit['IBMnew']); j,_=glbio.load(W+'rig_plain.glb')
names=[j['nodes'][int(k)]['name'] for k in fit['joints']]; ix={n:i for i,n in enumerate(names)}; NJ=len(names)
pos=lambda n:B[ix[n]][:3,3]
SEG=[('body','pelvis','spine_02',0.19),('body','spine_02','neck_01',0.21),('body','neck_01','Head',0.08),('body','Head','Head+',0.14),
     ('body','thigh_l','calf_l',0.12),('body','calf_l','foot_l',0.08),('body','thigh_r','calf_r',0.12),('body','calf_r','foot_r',0.08),
     ('body','foot_l','ball_l',0.07),('body','foot_r','ball_r',0.07)]
AR=float(os.environ.get('W7_ARMR','1'))
for s in 'lr':
    SEG+=[('arm_'+s,'upperarm_'+s,'lowerarm_'+s,0.075*AR),('arm_'+s,'lowerarm_'+s,'hand_'+s,0.065*AR),('arm_'+s,'hand_'+s,'tip_'+s,0.075)]
def P(n):
    if n=='Head+': return pos('Head')+np.array([0,0.2,0])
    if n.startswith('tip_'): h=pos('hand_'+n[-1]); m=pos('middle_02_'+n[-1]); return h+(m-h)*2.4
    return pos(n)
def segdist(X,a,b):
    ab=b-a; t=np.clip(((X-a)@ab)/(ab@ab),0,1); return np.linalg.norm(X-(a+t[:,None]*ab),axis=1)
def region(X):
    best=np.full(len(X),np.inf); reg=np.empty(len(X),object)
    for r,a,b,rad in SEG:
        d=segdist(X,P(a),P(b))/rad; m=d<best; best[m]=d[m]; reg[m]=r
    return reg
o=np.load(src_npz)
Ws=np.zeros((len(o['P']),NJ))
for c in range(4): np.add.at(Ws,(np.arange(len(Ws)),o['J'][:,c]),o['W'][:,c])
armb={s:[ix[n] for n in names if n.endswith('_'+s) and n.split('_')[0] in ('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')] for s in 'lr'}
src_arm={s:Ws[:,armb[s]].sum(1) for s in 'lr'}
k,b=glbio.load(mesh_glb); p=k['meshes'][0]['primitives'][0]
Q=glbio.acc(k,b,p['attributes']['POSITION']); N=glbio.acc(k,b,p['attributes']['NORMAL']); idx=glbio.acc(k,b,p['indices']).ravel()
Q=(Q-[0,-0.952,0])*S+[0,-0.48,0]
reg=region(Q)
# Session 29: pouches/holsters on the hip sit inside the hand's reach in the A-pose and were taken by the forearm
# (they flew with the arm). Below the wrist + 10 cm, anything more than INB m inboard of the arm's axis is body.
INB=float(os.environ.get('W7_INBOARD','0.042')); BACK=float(os.environ.get('W7_BACK','0.065'))
for s_,sg in (('l',1),('r',-1)):
    e_,w_,t_=P('lowerarm_'+s_),P('hand_'+s_),P('tip_'+s_)
    m=(reg=='arm_'+s_)&(Q[:,1]<w_[1]+0.10)
    yy=Q[m,1]; ax=np.where(yy>w_[1],np.interp(yy,[w_[1],e_[1]],[w_[0],e_[0]]),np.interp(yy,[t_[1],w_[1]],[t_[0],w_[0]]))
    az=np.where(yy>w_[1],np.interp(yy,[w_[1],e_[1]],[w_[2],e_[2]]),np.interp(yy,[t_[1],w_[1]],[t_[2],w_[2]]))
    back=az-Q[m,2]   # holsters also sit behind the forearm: more than BACK m behind its axis is body
    inb=sg*(ax-Q[m,0]); mv=np.where(m)[0][(inb>INB)|(back>BACK)]; reg[mv]='body'
    print('arm_'+s_,'inboard verts moved to body',len(mv))
Wq=np.zeros((len(Q),NJ))
def xfer(sel_src,sel_dst):
    if not sel_dst.any(): return
    t=cKDTree(o['P'][sel_src]); d,nn=t.query(Q[sel_dst],k=12); src=np.where(sel_src)[0][nn]
    dot=np.einsum('nkj,nj->nk',o['N'][src],N[sel_dst]); w=1/(d+0.004)**2*np.clip(dot+0.35,0.05,None); w/=w.sum(1,keepdims=True)
    Wq[sel_dst]=np.einsum('nk,nkj->nj',w,Ws[src])
for s in 'lr': xfer(src_arm[s]>0.5, reg=='arm_'+s)
xfer((src_arm['l']<0.5)&(src_arm['r']<0.5), reg=='body')
print({r:int((reg==r).sum()) for r in ('body','arm_l','arm_r')})
key=np.round(Q,5); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel()
tri=idx.reshape(-1,3); e=inv[np.r_[tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]]
n=inv.max()+1; A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A.data[:]=1
Dinv=diags(1/np.maximum(A.sum(1).A1,1))
Wu=np.zeros((n,NJ)); np.add.at(Wu,inv,Wq); Wu/=np.bincount(inv,minlength=n)[:,None]
for it in range(int(sys.argv[5]) if len(sys.argv)>5 else 4): Wu=0.5*Wu+0.5*(Dinv@(A@Wu))
Wq=Wu[inv]
# smoothing bleeds forearm/hand weight into hip pouches next to the hand: body vertices get none (session 29)
fore=[ix[n] for n in names if n.split('_')[0] in ('lowerarm','hand','index','middle','ring','pinky','thumb')]
bm=reg=='body'; Wb=Wq[bm]; Wb[:,fore]=0; sm=Wb.sum(1,keepdims=True); ok=sm[:,0]>1e-6
Wb[ok]/=sm[ok]; Wq[np.where(bm)[0][ok]]=Wb[ok]
# ...and the reverse: forearm/hand vertices (below the elbow) take only their own arm chain (smoothing across a hand
# resting on the thigh gave hand vertices thigh weight; they hung as flaps when the arm rose)
for s_ in 'lr':
    ch=[ix[n] for n in names if n.endswith('_'+s_) and n.split('_')[0] in ('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')]
    am=np.where((reg=='arm_'+s_)&(Q[:,1]<P('lowerarm_'+s_)[1]))[0]; keep=np.zeros(NJ,bool); keep[ch]=True
    Wa=Wq[am]*keep; sa=Wa.sum(1,keepdims=True); ok2=sa[:,0]>1e-6; Wa[ok2]/=sa[ok2]; Wq[am[ok2]]=Wa[ok2]
# FINGERS: Meshy hands are mittens; finger curls tear them into spikes, so fingers follow the hand bone
for nm_,k_ in list(ix.items()):
    if nm_.split('_')[0] in ('index','middle','ring','pinky','thumb'): Wq[:,ix['hand_'+nm_[-1]]]+=Wq[:,k_]; Wq[:,k_]=0
top=np.argsort(-Wq,1)[:,:4]; tw=np.take_along_axis(Wq,top,1); tw/=tw.sum(1,keepdims=True)
np.savez(out,J=top.astype(np.uint16),W=tw.astype(np.float32),Q=Q,N=N)
from collections import Counter; print(Counter(names[x] for x in top[:,0]).most_common(20))
