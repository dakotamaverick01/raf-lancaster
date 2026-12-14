# Fit the w7_rig skeleton to a Meshy man (A-pose) and transfer skin weights from today's man_near.
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, glbio, json
from scipy.spatial import cKDTree
WD=os.environ.get('W7_WORK','/home/claude/work/').rstrip('/')+'/'; RIG=WD+'rig_plain.glb'
j,b=glbio.load(RIG); nodes=j['nodes']; name={n.get('name'):i for i,n in enumerate(nodes)}
W,par=glbio.worlds(j)
skin=j['skins'][0]; joints=skin['joints']; IBM=glbio.acc(j,b,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
print('IBM vs inv(rest) max err', max(np.abs(IBM[k]@W[jn]-np.eye(4)).max() for k,jn in enumerate(joints)))
# targets (glTF metres, man faces +Z, his left = +X), from the arm cross-sections of the fitted Meshy mesh
# Man 1's values; others via W7_T='{"S":[..],"E":[..],"Wr":[..]}' (his left arm)
T={'L':json.loads(os.environ['W7_T']) if os.environ.get('W7_T') else dict(S=[0.215,0.955,-0.065],E=[0.372,0.645,-0.060],Wr=[0.405,0.425,0.020])}
T['R']={k:[-v[0],v[1],v[2]] for k,v in T['L'].items()}
def rot_between(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b
    if np.linalg.norm(v)<1e-9: return np.eye(3)
    vx=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+vx+vx@vx/(1+c)
new_local={}   # node index -> 4x4 local matrix in the BIND pose
rest_trans={}  # node index -> new rest translation (bone length / joint position changes)
for sd,s in (('L','l'),('R','r')):
    t={k:np.array(v) for k,v in T[sd].items()}
    cla,up,lo,ha=name['clavicle_'+s],name['upperarm_'+s],name['lowerarm_'+s],name['hand_'+s]
    Wc=W[cla]
    # upperarm head moves to S (in clavicle space)
    tr_up=(np.linalg.inv(Wc)@np.r_[t['S'],1])[:3]; rest_trans[up]=tr_up
    Lup=np.linalg.norm(t['E']-t['S']); Llo=np.linalg.norm(t['Wr']-t['E'])
    rest_trans[lo]=np.array([0,Lup,0]); rest_trans[ha]=np.array([0,Llo,0])
    # bind rotations: point upperarm +Y at E, lowerarm +Y at Wr (minimal rotation from T-pose)
    Rup_w=W[up][:3,:3]; d_old=Rup_w[:,1]; Rup_new=rot_between(d_old,t['E']-t['S'])@Rup_w
    Rlo_w_old=W[lo][:3,:3]; rel=Rup_w.T@Rlo_w_old       # T-pose elbow relation
    Rlo_tmp=Rup_new@rel; Rlo_new=rot_between(Rlo_tmp[:,1],t['Wr']-t['E'])@Rlo_tmp
    M=np.eye(4); M[:3,:3]=Wc[:3,:3].T@Rup_new; M[:3,3]=tr_up; new_local[up]=M
    M=np.eye(4); M[:3,:3]=Rup_new.T@Rlo_new; M[:3,3]=[0,Lup,0]; new_local[lo]=M
    M=glbio.local(nodes[ha]).copy(); M[:3,3]=[0,Llo,0]; new_local[ha]=M
    print(sd,'upper',round(Lup,3),'(rig 0.251) lower',round(Llo,3),'(rig 0.244)')
B,_=glbio.worlds(j,new_local)        # bind-pose worlds
for s in 'lr':
    print(s,'bind elbow',np.round(B[name['lowerarm_'+s]][:3,3],3),'wrist',np.round(B[name['hand_'+s]][:3,3],3))
# R = same A-pose directions but the rig's own joint positions and bone lengths (the owner: arms too long, hands off)
ovR={}
for s_ in 'lr':
    up,lo=name['upperarm_'+s_],name['lowerarm_'+s_]
    for n_ in (up,lo):
        M=glbio.local(nodes[n_]).copy(); M[:3,:3]=new_local[n_][:3,:3]; ovR[n_]=M
R,_=glbio.worlds(j,ovR)
Aw=np.stack([B[jn] for jn in joints]); Rw=np.stack([R[jn] for jn in joints])
Sc=np.tile(np.eye(4),(len(joints),1,1))
for s_ in 'lr':
    Sc[joints.index(name['upperarm_'+s_])][1,1]=0.2510/np.linalg.norm(np.array(T['L']['E'])-np.array(T['L']['S']))
    Sc[joints.index(name['lowerarm_'+s_])][1,1]=np.linalg.norm(nodes[name['hand_'+s_]]['translation'])/np.linalg.norm(np.array(T['L']['Wr'])-np.array(T['L']['E']))
D=np.einsum('kij,kjl,klm->kim',Rw,Sc,np.linalg.inv(Aw))   # per-bone deformation A-space -> R-space
print('upper scale',round(Sc[joints.index(name['upperarm_l'])][1,1],3),'lower',round(Sc[joints.index(name['lowerarm_l'])][1,1],3))
for s_ in 'lr': print(s_,'R elbow',np.round(R[name['lowerarm_'+s_]][:3,3],3),'wrist',np.round(R[name['hand_'+s_]][:3,3],3))
np.savez(WD+'fit.npz',joints=np.array(joints),IBMnew=np.linalg.inv(Rw),D=D,Abind=Aw,
         rest_idx=np.zeros(0,int),rest_tr=np.zeros((0,3)))
# --- pose today's man_near into the bind pose
m=name['man_near']; p=j['meshes'][nodes[m]['mesh']]['primitives'][0]['attributes']
P=glbio.acc(j,b,p['POSITION']); N=glbio.acc(j,b,p['NORMAL']); J=glbio.acc(j,b,p['JOINTS_0']).astype(int); Wt=glbio.acc(j,b,p['WEIGHTS_0'])
Mk=np.stack([B[jn]@IBM[k] for k,jn in enumerate(joints)])
Ph=np.c_[P,np.ones(len(P))]; Pp=np.zeros((len(P),3)); Np=np.zeros((len(P),3))
for c in range(4):
    Mc=Mk[J[:,c]]; Pp+=Wt[:,c,None]*np.einsum('nij,nj->ni',Mc,Ph)[:,:3]; Np+=Wt[:,c,None]*np.einsum('nij,nj->ni',Mc[:,:3,:3],N)
Np/=np.linalg.norm(Np,axis=1,keepdims=True)+1e-9
np.savez(WD+'old_bind.npz',P=Pp,N=Np,J=J,W=Wt)
print('old man posed', Pp.min(0).round(3), Pp.max(0).round(3))
