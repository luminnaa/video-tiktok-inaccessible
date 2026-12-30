import * as T from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
await Promise.all([document.fonts.load('100px Anton'),document.fonts.load('600 60px Fredoka')]);
const story=await(await fetch('story.json')).json(),PA=story.pauses;
const W=1080,H=1920,FPS=30,TOT=story.duree+PA.reduce((a,p)=>a+p[1],0);
// temps de la vidéo -> temps de la scène (figé pendant les dialogues)
let rt=0,hold=0,talk=null,aim=null,hT=0;
function clock(x){rt=x;hold=0;talk=null;let off=0;for(const[t0,d,L,ai]of PA){const a=t0+off;if(x<a)break;if(x<a+d){const u=x-a;hold=sm(u/.3)*sm((d-u)/.3);aim=ai;hT=t0;L.forEach((l,i)=>{const e=i+1<L.length?L[i+1][2]:d;if(u>=l[2]&&u<e){const o=L[i-1]||L[i+1];talk={who:l[0],to:o?o[0]:l[0],s:l[1],u:u-l[2],d:Math.min(e-l[2],l[3]+.5),env:l[4]}}});if(talk&&talk.u>=talk.d)talk=null;return t0}off+=d}return x-off}
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lp=(a,b,u)=>a+(b-a)*u,sm=u=>{u=cl(u);return u*u*(3-2*u)};
// images clés : [temps, valeur, type] ; type 'l' linéaire, 'i' accélère, 'o' ralentit, sinon doux
const kf=(t,K)=>{if(t<=K[0][0])return K[0][1];for(let i=1;i<K.length;i++)if(t<K[i][0]){const[a,v]=K[i-1],[b,w,e]=K[i];let u=(t-a)/(b-a);u=e=='l'?u:e=='i'?u*u:e=='o'?1-(1-u)**2:sm(u);return lp(v,w,u)}return K.at(-1)[1]};
const wob=(t,t0,a,f=16,d=5)=>t<t0?0:a*Math.exp(-(t-t0)*d)*Math.sin((t-t0)*f);
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(W,H,false);R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=1.02;
const S=new T.Scene();S.background=new T.Color('#7fd0f5');S.fog=new T.Fog('#a9e0f7',22,60);
{const pm=new T.PMREMGenerator(R);S.environment=pm.fromScene(new RoomEnvironment(),.04).texture;S.environmentIntensity=.35}
const cam=new T.PerspectiveCamera(34,W/H,.1,120);
S.add(new T.HemisphereLight('#dff4ff','#8fbf6a',1.35));
const sun=new T.DirectionalLight('#fff0d0',3.1);sun.position.set(-5,11,7);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-8,right:8,top:8,bottom:-8,near:1,far:30});sun.shadow.bias=-.0006;sun.shadow.normalBias=.03;sun.shadow.radius=5;S.add(sun);
// décor mat : matériau simple, bien plus rapide à calculer
const M=(c,r=.45,o={})=>r>=.9?new T.MeshLambertMaterial({color:c,emissive:c,emissiveIntensity:c=='#ffffff'?0:.1,...o}):new T.MeshStandardMaterial({color:c,roughness:r,...o});
const mesh=(g,m,p,x=0,y=0,z=0,s)=>{const o=new T.Mesh(g,m);o.position.set(x,y,z);if(s)Array.isArray(s)?o.scale.set(...s):o.scale.setScalar(s);o.castShadow=o.receiveShadow=true;p.add(o);return o};
const sp=new T.SphereGeometry(1,40,28),grp=(p,x=0,y=0,z=0)=>{const g=new T.Group();g.position.set(x,y,z);p.add(g);return g};
const rnd=i=>{const s=Math.sin(i*127.1+3.3)*43758.5453;return s-Math.floor(s)};
// décor
const gr=mesh(new T.CircleGeometry(70,64),M('#3f8f27',.95),S);gr.rotation.x=-Math.PI/2;gr.castShadow=false;
const path=mesh(new T.PlaneGeometry(26,2.7),M('#eabf78',.95),S,-1,.012,0);path.rotation.x=-Math.PI/2;path.castShadow=false;
for(let i=0;i<11;i++){const h=mesh(sp,M(i%2?'#66bd55':'#8ad766',.95),S,-14+i*5.2,-1.5,-22-rnd(i)*9,[6+rnd(i)*3,4+rnd(i+4)*3.5,4]);h.castShadow=false}
for(const[x,z,s]of[[-3.6,-6,1.1],[4.6,-7.5,1.4],[7.5,-4.5,1],[.8,-10,1.2],[9.8,-10,1.6]]){const g=grp(S,x,0,z);g.scale.setScalar(s);mesh(new T.CylinderGeometry(.16,.24,1.5,12),M('#9a6440',.9),g,0,.75);mesh(sp,M('#3fa35a',.9),g,0,2.1,0,[1,1.05,1]);mesh(sp,M('#55b866',.9),g,.5,1.75,.35,.62);mesh(sp,M('#49ad60',.9),g,-.55,1.85,.2,.6)}
for(let i=0;i<46;i++){const x=-8+rnd(i)*17,z=-7+rnd(i+70)*12;if(Math.abs(z)<1.7)continue;mesh(sp,M(['#fff','#ffd84a','#ff8fb8'][i%3],.7),S,x,.13,z,[.075,.06,.075]);mesh(sp,M('#58ad48',.9),S,x,.05,z,[.1,.09,.1])}
{const n=25000,g=new T.ConeGeometry(.016,.2,3,1,true);g.translate(0,.1,0);const im=new T.InstancedMesh(g,M('#ffffff',.9),n),d=new T.Object3D(),k=new T.Color();for(let i=0;i<n;i++){let x=-9+rnd(i)*17,z=-9+rnd(i+.37)*18.5;if(Math.abs(z)<1.38+rnd(i+.9)*.1)z=(z<0?-1:1)*(1.42+rnd(i+.2)*2.5);d.position.set(x,0,z);d.rotation.set((rnd(i+.11)-.5)*.7,rnd(i+.5)*6,(rnd(i+.61)-.5)*.7);d.scale.set(1,.5+rnd(i+.77)*.8,1);d.updateMatrix();im.setMatrixAt(i,d.matrix);im.setColorAt(i,k.setHSL(.26+rnd(i+.4)*.05,.62,.13+rnd(i+.8)*.13))}im.receiveShadow=true;S.add(im)}
const clouds=[];for(let i=0;i<6;i++){const g=grp(S,-14+i*6,8.5+rnd(i)*5,-26);for(let j=0;j<4;j++){const m=mesh(sp,new T.MeshBasicMaterial({color:'#ffffff',fog:false}),g,j*1.15-1.7,rnd(i*5+j)*.5,0,[1.2,.75+rnd(i+j)*.45,.8]);m.castShadow=false}clouds.push(g)}
// porte
const wk=document.createElement('canvas');wk.width=512;wk.height=1024;{const c=wk.getContext('2d');c.fillStyle='#c23a26';c.fillRect(0,0,512,1024);for(let i=0;i<900;i++){c.fillStyle=`rgba(${rnd(i)>.5?'90,15,8':'255,130,90'},${.05+rnd(i+.2)*.12})`;c.fillRect(rnd(i+.4)*512,rnd(i+.6)*1024,1+rnd(i+.1)*3,80+rnd(i+.8)*300)}for(let x=0;x<512;x+=102){c.fillStyle='rgba(40,5,2,.75)';c.fillRect(x-3,0,6,1024)}}
const wt=new T.CanvasTexture(wk);wt.colorSpace=T.SRGBColorSpace;const woodM=M('#ffffff',.55,{map:wt,bumpMap:wt,bumpScale:3});
const DX=1.2,DH=2.75,frame=M('#fff4e2',.5),door=grp(S,DX,0,-.9);
for(const z of[-1.02,1.02])mesh(new T.BoxGeometry(.34,DH+.2,.22),frame,S,DX+.06,DH/2+.1,z);mesh(new T.BoxGeometry(.4,.26,2.42),frame,S,DX+.06,DH+.2,0);
mesh(new T.BoxGeometry(.13,DH,1.8),woodM,door,0,DH/2+.02,.9);
for(const y of[.62])mesh(new T.BoxGeometry(.17,.8,1.35),M('#b93522',.45),door,0,y,.9);
for(const s of[-1,1]){mesh(sp,M('#ffcf3f',.2,{metalness:.5}),door,s*.17,1.2,1.62,.11)}
const tc=document.createElement('canvas');tc.width=640;tc.height=300;{const c=tc.getContext('2d');c.fillStyle='#fff';c.fillRect(0,0,640,300);c.strokeStyle='#1c1c28';c.lineWidth=18;c.strokeRect(16,16,608,268);c.fillStyle='#1c1c28';c.font='220px Anton';c.textAlign='center';c.textBaseline='middle';c.fillText('TIREZ',320,163)}
const tx=new T.CanvasTexture(tc);tx.colorSpace=T.SRGBColorSpace;tx.anisotropy=8;const sign=mesh(new T.PlaneGeometry(1.5,.7),M('#fff',.6,{map:tx}),door,-.075,2.05,.9);sign.rotation.y=-Math.PI/2;
// personnages : ils regardent vers +x
// textures dessinées par code (tissu, peau, bois)
function tex(w,h,fn,rx=1,ry=1,color){const k=document.createElement('canvas');k.width=w;k.height=h;fn(k.getContext('2d'),w,h);const t=new T.CanvasTexture(k);t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(rx,ry);t.anisotropy=4;if(color)t.colorSpace=T.SRGBColorSpace;return t}
const weave=tex(64,64,(c,w,h)=>{for(let y=0;y<h;y+=4)for(let x=0;x<w;x+=4){const v=((x+y)/4%2?170:95)+rnd(x*7+y)*40;c.fillStyle=`rgb(${v},${v},${v})`;c.fillRect(x,y,4,4)}},16,10);
const grain=tex(256,256,(c,w,h)=>{c.fillStyle='#808080';c.fillRect(0,0,w,h);for(let i=0;i<5000;i++){const v=100+rnd(i)*60;c.fillStyle=`rgb(${v},${v},${v})`;c.fillRect(rnd(i+.3)*w,rnd(i+.7)*h,2,2)}},3,3);
const strands=tex(256,64,(c,w,h)=>{for(let x=0;x<w;x++){const v=70+rnd(x)*150;c.fillStyle=`rgb(${v},${v},${v})`;c.fillRect(x,0,1,h)}},2,1);
const cloth=c=>M(c,.88,{bumpMap:weave,bumpScale:1.2}),skinM=c=>M(c,.52,{bumpMap:grain,bumpScale:.35}),hairM=c=>M(c,.6,{bumpMap:strands,bumpScale:4});
const blk=M('#15131c',.3),wht=M('#fbf8f2',.12);
const limb=(r1,r2,l)=>{const p=[];for(let i=0;i<=6;i++){const a=i/6*1.5708;p.push(new T.Vector2(r2*Math.sin(a)+1e-4,-l-r2*Math.cos(a)))}for(let i=0;i<=6;i++){const a=i/6*1.5708;p.push(new T.Vector2(r1*Math.cos(a)+1e-4,r1*Math.sin(a)))}return new T.LatheGeometry(p,22)};
const lathe=a=>new T.LatheGeometry(new T.SplineCurve(a.map(q=>new T.Vector2(...q))).getPoints(40),40);
function human(id,o){const root=grp(S),tilt=grp(root,0,.7),sq=grp(tilt),k=o.w||1,sk=skinM(o.skin),sk2=skinM(o.skin2),sh=cloth(o.shirt),pt=cloth(o.pants),hr=hairM(o.hair);
 // bassin et torse
 mesh(sp,pt,tilt,0,.02,0,[.165*k,.15,.205*k]);
 const tr=mesh(lathe([[.17*k,-.03],[.185*k,.02],[(o.belly||.18)*k,.16],[.215*k,.38],[.225*k,.5],[.17*k,.6],[.085,.655],[.07,.67]]),sh,sq);tr.scale.x=.8;
 const belt=mesh(new T.TorusGeometry(.18*k,.022,10,40),M(o.belt||'#3b2618',.5),sq,0,.0);belt.rotation.x=1.571;belt.scale.x=.82;
 const col=mesh(new T.TorusGeometry(.088,.024,10,30),cloth(o.trim),sq,0,.645);col.rotation.x=1.571;
 if(o.hood){const h=mesh(sp,sh,sq,-.14,.6,0,[.13,.1,.19]);h.rotation.z=.4;for(const s of[-1,1])mesh(new T.CapsuleGeometry(.009,.15,4,8),wht,sq,.176,.47,s*.05);const p=mesh(new T.CapsuleGeometry(.05,.16,6,14),sh,sq,.135,.17);p.rotation.x=1.571;p.scale.x=.7}
 if(o.straps){for(const s of[-1,1]){const b=mesh(new T.BoxGeometry(.02,.36,.05),pt,sq,.165,.42,s*.1);b.rotation.z=.12;mesh(sp,M('#d9b13b',.3,{metalness:.7}),sq,.186,.33,s*.1,[.01,.02,.02])}const b=mesh(new T.CapsuleGeometry(.1,.1,8,20),pt,sq,.1,.2);b.scale.set(.62,1.05,1.3)}
 mesh(new T.CylinderGeometry(.068*k**.7,.08*k**.7,.17,22),sk,sq,0,.7);
 // tête
 const head=grp(sq,.02,.98);mesh(sp,sk,head,0,.03,0,[.245,.265,.225]);mesh(sp,sk,head,.045,-.125,0,[.185*(o.jaw||1),.15,.165*(o.jaw||1)]);
 for(const s of[-1,1]){mesh(sp,sk,head,.105,-.07,s*.095,[.1,.09,.09]);const e=mesh(sp,sk,head,-.01,-.02,s*.225,[.05,.075,.028]);e.rotation.y=-s*.35;mesh(sp,sk2,head,.004,-.02,s*.243,[.026,.045,.014]);mesh(sp,M(o.blush,.7,{transparent:true,opacity:.35}),head,.175,-.085,s*.115,[.045,.035,.045]).castShadow=false}
 mesh(sp,sk,head,.262,-.045,0,[.055*(o.nose||1),.042*(o.nose||1),.048*(o.nose||1)]);const br=mesh(new T.CapsuleGeometry(.022,.09,6,12),sk,head,.238,.01,0);br.rotation.z=-.2;for(const s of[-1,1])mesh(sp,sk,head,.247,-.055,s*.036*(o.nose||1),[.03,.026,.026]);
 const eyes=[],pup=[],lids=[],brow=[];for(const s of[-1,1]){const e=grp(head,.175,.045,s*.092);mesh(sp,wht,e,0,0,0,[.062,.066,.066]);const p=grp(e);mesh(sp,M(o.iris,.25),p,.046,0,0,[.02,.034,.034]);mesh(sp,blk,p,.056,0,0,[.013,.019,.019]);mesh(sp,new T.MeshBasicMaterial({color:'#fff'}),p,.066,.013,.009,.0065);
  const lid=mesh(new T.SphereGeometry(.073,26,14,0,6.284,0,1.05),sk,e);lid.rotation.z=.18;const low=mesh(new T.SphereGeometry(.071,26,14,0,6.284,2.25,.89),sk,e);low.rotation.z=-.12;
  if(o.lash){const l=mesh(new T.TorusGeometry(.066,.0075,6,18,1.7),blk,e,.012,.02,0);l.rotation.set(0,1.571,0);l.rotation.order='YXZ';l.rotation.z=.72;l.position.x=.03}
  lids.push(mesh(sp,sk2,e,.004,0,0,[.07,.072,.072]));eyes.push(e);pup.push(p);const b=grp(head,.224,.122,s*.095);const bm=mesh(new T.CapsuleGeometry(o.browT||.014,.085,6,10),hr,b);bm.rotation.x=1.571;b.rotation.y=-s*.38;brow.push(b)}
 const mouth=grp(head,.212,-.152,0);mesh(sp,M(o.lip,.45),mouth,0,0,0,[.03,.066,.085]);mesh(sp,M('#3d0a14',.7),mouth,.009,0,0,[.027,.05,.07]);mesh(sp,wht,mouth,.014,.032,0,[.022,.014,.052]);const tongue=mesh(sp,M('#e0566c',.4),mouth,.014,-.026,0,[.024,.017,.044]);
 // cheveux
 const cap=mesh(new T.SphereGeometry(1,40,26,0,6.284,0,1.62),hr,head,-.02,.045,0,[.262,.262,.243]);cap.rotation.z=.42;
 if(o.style=='meche')for(let i=0;i<9;i++){const a=-1.1+i*.275,t=mesh(new T.ConeGeometry(.045,.15,10),hr,head,.205*Math.cos(a),.16+rnd(i)*.015,.2*Math.sin(a));t.rotation.set(0,-a,-2.3-rnd(i+3)*.4,'YXZ')}
 if(o.style=='queue'){for(let i=0;i<7;i++)mesh(sp,hr,head,-.27-.035*Math.sin(i*.5)*2,.08-i*.075,0,[.075-.005*i,.075,.075-.006*i]);mesh(new T.TorusGeometry(.05,.02,8,20),M('#ff5b6e',.5),head,-.245,.1).rotation.y=1.571;const f=mesh(sp,hr,head,.1,.175,.04,[.14,.055,.17]);f.rotation.z=-.5}
 if(o.style=='barbe'){const b=mesh(new T.SphereGeometry(1,36,20,0,6.284,1.75,1.4),hr,head,.045,-.075,0,[.205,.235,.205]);b.rotation.z=-.22;for(const s of[-1,1]){const m=mesh(new T.CapsuleGeometry(.024,.075,6,12),hr,head,.243,-.103,s*.045);m.rotation.set(1.571-s*.35,0,0);mesh(sp,hr,head,.03,-.09,s*.195,[.07,.11,.03])}}
 // bras : épaule, coude, main à cinq doigts
 const elb=[],wr=[],arms=[-1,1].map(s=>{const g=grp(sq,0,.54,s*.235*k),r=.062*k;mesh(limb(r*1.12,r*.92,.24),o.sleeve=='court'?sk:sh,g);if(o.sleeve=='court')mesh(limb(r*(k>1?1.17:1.3),r*(k>1?1.2:1.3),.1),sh,g);const f=grp(g,0,-.25);mesh(limb(r*.92,r*.7,.2),o.sleeve=='long'?sh:sk,f);if(o.sleeve=='long')mesh(new T.CylinderGeometry(r*.86,r*.86,.04,20),cloth(o.trim),f,0,-.215);
  const h=grp(f,0,-.25),q=k**.6;mesh(sp,sk,h,0,-.035*q,0,[.05*q,.06*q,.028*q]);for(let i=0;i<4;i++){const fi=mesh(new T.CapsuleGeometry(.0125*q,.055*q,4,10),sk,h,(-.034+i*.0225)*q,(-.115+(i==0?.012:0))*q,0);fi.rotation.z=(i-1.5)*.09}const th=mesh(new T.CapsuleGeometry(.0145*q,.045*q,4,10),sk,h,.055*q,-.045*q,0);th.rotation.z=.75;elb.push(f);wr.push(h);return g});
 const knee=[],legs=[-1,1].map(s=>{const g=grp(tilt,0,-.02,s*.1*k),r=.088*k**.7;mesh(limb(r*1.1,r*.86,.29),pt,g);const f=grp(g,0,-.3);mesh(limb(r*.86,r*.74,.24),pt,f);const c=mesh(new T.CylinderGeometry(r*.8,r*.86,.05,20),pt,f,0,-.25);
  mesh(sp,M(o.shoe,.5),f,.045,-.315,0,[.135,.062,.066]);mesh(sp,M(o.shoe,.5),f,-.025,-.29,0,[.075,.075,.062]);mesh(new T.CapsuleGeometry(.062,.13,6,16),wht,f,.035,-.355,0,[.42,1,1]).rotation.z=1.571;for(let i=0;i<3;i++){const l=mesh(new T.CapsuleGeometry(.006,.05,4,6),wht,f,.055+i*.03,-.254-i*.011,0);l.rotation.x=1.571}knee.push(f);return g});
 const top=grp(head,-.015,.25);let spin;
 if(o.hat=='helice'){mesh(new T.SphereGeometry(.268,32,16,0,7,0,1.57),cloth('#e2483d'),top,0,-.05).scale.y=.72;const v=mesh(new T.CylinderGeometry(.16,.16,.018,28),cloth('#ffd23f'),top,.2,-.045);v.scale.z=1.15;mesh(new T.CylinderGeometry(.012,.012,.13),blk,top,0,.19);spin=grp(top,0,.25);mesh(sp,M('#ffd23f'),spin,.12,0,0,[.12,.012,.035]);mesh(sp,M('#41c96b'),spin,-.12,0,0,[.12,.012,.035])}
 if(o.hat=='cone'){mesh(new T.CylinderGeometry(.03,.2,.52,32),M('#ff6a16',.45),top,0,.25);mesh(new T.CylinderGeometry(.095,.135,.12,32),wht,top,0,.27);mesh(new T.BoxGeometry(.5,.035,.5),M('#ff6a16',.5),top,0,-.0)}
 if(o.hat=='casserole'){const c=M('#b9c0c8',.22,{metalness:.85});mesh(new T.CylinderGeometry(.275,.268,.22,40),c,top,0,.05);mesh(new T.TorusGeometry(.272,.012,8,40),c,top,0,-.06).rotation.x=1.571;const h=mesh(new T.CapsuleGeometry(.024,.32,6,14),blk,top,-.46,.02);h.rotation.z=1.5}
 const stars=grp(root);for(let i=0;i<4;i++)mesh(new T.OctahedronGeometry(.06),new T.MeshBasicMaterial({color:'#ffe13f'}),stars,Math.cos(i*1.571)*.36,0,Math.sin(i*1.571)*.36).castShadow=false;
 const sweat=[0,1,2].map(()=>mesh(sp,M('#8fdcff',.05),root,0,0,0,.05));
 return{id,o,root,tilt,sq,head,eyes,pup,lids,brow,mouth,tongue,arms,elb,wr,legs,knee,spin,stars,sweat}}
const A=human('A',{skin:'#eab08c',skin2:'#d88e6c',blush:'#e8705c',lip:'#c9705f',iris:'#3f7fb5',hair:'#5a3620',shirt:'#2d74d6',trim:'#1f57a8',pants:'#39465e',shoe:'#e2483d',sleeve:'long',hood:1,style:'meche',hat:'helice',nose:1.05}),
B=human('B',{skin:'#a86b45',skin2:'#8b5333',blush:'#b8493a',lip:'#a13d44',iris:'#5b3418',hair:'#1f1512',shirt:'#f6bd27',trim:'#d99a12',pants:'#3d6fa8',shoe:'#f4f0e8',sleeve:'court',straps:1,style:'queue',hat:'cone',lash:1,w:.9,nose:.85}),
C=human('C',{skin:'#e3a17c',skin2:'#c98260',blush:'#e0604e',lip:'#b9604f',iris:'#4f7a3f',hair:'#7a3516',shirt:'#e8579a',trim:'#b93a75',pants:'#4a4038',shoe:'#4b2f1f',sleeve:'court',style:'barbe',hat:'casserole',w:1.5,belly:.225,jaw:1.12,nose:1.35,browT:.022});
// canard
const duck=grp(S),dB=grp(duck);{const y=M('#fff6d8',.6),o=M('#ff8c1a',.5);mesh(sp,y,dB,0,.32,0,[.3,.23,.22]);const t=mesh(new T.ConeGeometry(.12,.28,16),y,dB,-.3,.42);t.rotation.z=.9;mesh(sp,y,dB,.2,.68,0,.18);mesh(sp,o,dB,.41,.65,0,[.13,.035,.09]);for(const s of[-1,1]){mesh(sp,blk,dB,.3,.74,s*.115,.03);mesh(sp,M('#f0dfa8',.6),dB,-.03,.36,s*.2,[.2,.13,.06])}
 mesh(new T.CylinderGeometry(.075,.075,.14,18),blk,dB,.18,.9);mesh(new T.CylinderGeometry(.15,.15,.02,18),blk,dB,.18,.84)}
const dF=[-1,1].map(s=>{const g=grp(duck,0,.14,s*.1);mesh(sp,M('#ff8c1a',.5),g,.05,-.11,0,[.11,.025,.07]);return g});
const CAMY=-2.13,puffs=[...Array(26)].map(()=>{const m=mesh(sp,new T.MeshStandardMaterial({color:'#fff6e0',roughness:1,emissive:'#b8a888',emissiveIntensity:.5}),S);m.castShadow=false;return m});
// pose : x,z,y,yaw,tilt(arrière +),flat(écrasé vers x),sqy,run(0..1),arm(0 pend,1 devant,2 en l'air),dizzy,push,look
// ouverture de la bouche d'après le volume réel de la voix
const mouthAt=k=>{const x=k.u*30,i=Math.floor(x),e=k.env;return lp(e[i]||0,e[i+1]||0,x-i)};
// direction du regard vers celui qui parle
function gaze(c,p){if(!hold||!talk)return 0;const id=talk.who==c.id?talk.to:talk.who;if(id==c.id||(hT==17.7&&c.id=='C'))return 0;const q=id=='D'?duck.position:{A,B,C}[id].root.position;let a=Math.atan2(-(q.z-p.z),q.x-p.x)-(p.yaw||0);a=Math.atan2(Math.sin(a),Math.cos(a));return cl(a,-.95,.95)*hold*.85}
function pose(c,t,p,s=1){c.root.position.set(p.x,p.y||0,p.z);c.root.rotation.y=p.yaw||0;c.root.scale.setScalar(s);
 const f=p.flat||0,sd0=c.id.charCodeAt(0),me=talk&&talk.who==c.id,say=me?mouthAt(talk):0,lie=(p.tilt||0)>.8,dz=p.dizzy||0;
 const q=(p.sqy||0)*.6+.008*Math.sin(rt*3+sd0),ph=rt*(p.rate||18),r=p.run||0,ti=p.tilt||0,ar=p.arm||0,still=!r&&!f&&!lie&&ar<.5;
 c.tilt.rotation.z=ti-r*.2;c.tilt.position.y=lp(.7,.25,Math.sin(cl(ti,0,1.57)))-(r?.05-.11*Math.abs(Math.sin(ph)):0)-(ti<-.2?.06:0);
 c.sq.scale.set(1-.72*f,(1+.1*f)*(1+q),1+.42*f);c.sq.rotation.set(p.sway||0,r*Math.sin(ph)*.22,still?-.02+.02*Math.sin(rt*2+sd0):0);
 c.legs.forEach((g,i)=>{const w=ph+i*Math.PI,kick=lie?dz*(.25+.25*Math.sin(rt*5+i*3)):0;g.rotation.z=r*(.25+.95*Math.sin(w))+kick+(ti<-.2&&!r?(i?.5:-.1):0);g.rotation.x=(i?-1:1)*(.05+.3*f+(lie?.12:0));c.knee[i].rotation.z=-r*(.25+1.25*Math.max(0,Math.cos(w)))-kick*1.5-(p.y>.2?.9:0)});
 const ges=me&&still?sm(talk.u/.25)*sm((talk.d-talk.u)/.25):0;
 c.arms.forEach((g,i)=>{const sd=i?1:-1,w=Math.sin(ph+i*Math.PI+Math.PI),gg=ges*(i||c.id=='C'?1:.35);
  g.rotation.z=(ar<=1?lp(.06,1.75,ar):lp(1.75,2.9,ar-1))+(ar<.9?r*w*.95:.12*Math.sin(rt*19+i*2)*r)+gg*(.55+.14*Math.sin(rt*8+i))+(lie?.1:0);
  g.rotation.x=-sd*(.12+.5*f+(ar>1.2?.25:0)+gg*.3+(lie?.75:0));c.elb[i].rotation.z=(ar<.9?.22+r*1.25:.22)+gg*(1.15+.3*Math.sin(rt*8+i+1))+(lie?.35:0);c.wr[i].rotation.z=ar>.9&&ar<1.3?1.15:ar>1.3?.5:gg*.4});
 const wd=p.wide||0;c.head.rotation.set((p.derp||0)*.05*Math.sin(rt*1.3+sd0)+dz*.16*Math.sin(rt*5),(lie||f>.3?0:gaze(c,p))+.06*Math.sin(rt*.9+sd0),(me?.06*Math.sin(rt*5)-.05*say:hold&&talk&&!lie?.045*Math.sin(rt*4+sd0)**3:0)+dz*.1*Math.cos(rt*5)+(ti<-.2?.3:0)+(p.up||0));
 c.eyes.forEach((e,i)=>{const o=1+.2*wd+.07*say;e.scale.set(1+.12*wd,o,o);c.lids[i].visible=!dz&&((rt+sd0*.83)%2.7<.11||f>.5);const b=c.brow[i];b.position.y=.122+.018*wd+.022*say;b.rotation.x=(i?1:-1)*(p.push||(r&&ar>.9)?.42:wd?-.3:dz?-.35:-.08)});
 c.pup.forEach((g,i)=>{const a=rt*12*(i?1:-1);g.rotation.y=dz?Math.cos(a)*.5:.1*Math.sin(Math.floor(rt*.9+sd0)*2.3)+(i?.05:-.05)*(p.derp||0);g.rotation.z=dz?Math.sin(a)*.5:0});
 const mo=me?.05+.85*say:hold?Math.min(.22,p.mouth||0):p.mouth||0;c.mouth.scale.set(1,.16+.95*mo,1.08-.25*mo);c.tongue.visible=mo>.25;
 if(c.spin)c.spin.rotation.y=rt*(4+r*20);
 c.stars.visible=dz>.3;c.stars.rotation.y=rt*6;const h=lie?[-1.1,.85]:[0,2.45];c.stars.position.set(h[0],h[1],0);c.stars.children.forEach((m,i)=>m.rotation.y=rt*8+i);
 c.sweat.forEach((m,i)=>{const u=(rt*1.9+i/3)%1;m.visible=!!p.push;m.position.set(.25-u*.6,1.75+u*.6-u*u*1.2,(i-1)*.3);m.scale.setScalar(.034*(1-u*.6))})}
const HITS=[[.7,A,.6,.35],[4,B,.6,-.25],[10.6,C,.25,0],[18.8,C,.25,0]];
function camera(t){// position, cible
 let P=[-6.6,3.1,11.4],L=[-.45,1.8,0];
 if(t<2)P=[-6.1+.25*t,2.7,10.4],L=[.05,1.75,0];
 if(t>=5.6&&t<8.2)P=[-5.6,2.4,9.6],L=[-.0,1.75,0];
 if(t>=8.2&&t<12)P=[-7.6,3.1,13],L=[-.95,2.1,0];
 if(t>=12&&t<13.8)P=[-6.6,2.3,11.6],L=[-.95,1.6,.2];
 if(t>=13.8&&t<14.8){const u=t-13.8;P=[-3.3+.5*u,1.35,2.9-.35*u],L=[.75,1.55,.15]}
 if(t>=14.8&&t<16.8)P=[-6.8,2.8,11.4],L=[-.4,1.75,0];
 if(t>=16.8)P=[-7.6,3.1,13],L=[-.8,2.0,0];
 if(t>=18.9){const u=sm((t-18.95)/1.5);P=[lp(-7.6,-.8,u),lp(3.1,4.6,u),lp(13,19,u)];L=[lp(-.8,.45,u),lp(2,2,u),0]}
 let k=0;for(const[h,c]of HITS)k+=t>h?(c==C?.24:.09)*Math.exp(-(t-h)*7):0;if(t>8.2&&t<9.5)k+=.07*Math.exp(-((t-8.2)%.33)*14);if(t>11.8)k+=.13*Math.exp(-(t-11.8)*8);if(t>16.7)k+=.05*Math.exp(-(t-16.7)*9);
 if(hold&&aim)for(let i=0;i<3;i++)L[i]=lp(L[i],aim[i],hold);cam.fov=34*(1-(1-(aim?aim[3]:1))*hold);cam.updateProjectionMatrix();cam.position.set(P[0]+Math.sin(t*91)*k,P[1]+Math.sin(t*113)*k,P[2]);cam.lookAt(L[0]+Math.sin(t*91)*k*.7,L[1]+Math.cos(t*107)*k*.7,L[2])}
function world(t){
 const cy=(a,b)=>t>a&&t<b;
 // A : casque à hélice
 {let p={x:kf(t,[[0,-2.2],[.7,.86,'l'],[.82,.86],[1.25,-.75,'o'],[3,-.75],[3.4,-2.2],[5,-2.2],[5.6,.22],[8.3,.22],[9.2,-1.2],[11.9,-1.2],[12.25,-2.9],[16.8,-2.9],[17.1,-.75],[18.1,-.9],[18.8,.84,'i'],[18.95,.84],[19.4,-.7,'o']]),
  z:kf(t,[[0,.35],[2.9,.35],[3.4,1.25],[5,1.25],[5.6,.52],[8.3,.52],[9.1,1.6],[11.9,1.6],[12.25,1.15],[16.8,1.15],[17.1,1.6],[17.9,1.6],[18.7,.95]]),
  y:kf(t,[[.8,0],[1,.5,'o'],[1.25,0,'i'],[8.2,0]]),
  flat:kf(t,[[.66,0],[.72,1,'l'],[.82,.9],[.95,0],[18.76,0],[18.82,1,'l'],[18.94,.9],[19.1,0]]),
  tilt:kf(t,[[.85,0],[1.25,1.5,'i'],[2.7,1.5],[3,0],[5.5,0],[5.7,-.42],[8.2,-.42],[8.35,0],[18.95,0],[19.35,1.5,'i']]),
  yaw:kf(t,[[0,-.35],[3,-.35],[3.35,-1.1],[4.9,-.7],[5.3,-.3],[8.2,-.3],[8.45,-3.0],[9.4,-2.6],[9.9,-.7],[12,-.7],[12.25,-1.0],[13.7,-.8],[14.8,-.5],[17,-.4],[17.2,-1.1],[17.5,CAMY],[17.95,CAMY],[18.1,-.3]]),
  run:cy(-1,.7)||cy(3.02,3.4)||cy(5,8.25)||cy(8.5,9.15)||cy(11.95,12.25)||cy(16.8,17.1)||cy(18.1,18.8)?1:0,arm:t<.7?1.8:cy(5.5,8.2)||cy(18.1,19)?1:t>10&&t<11.5?1.9:.05,
  dizzy:cy(.8,2.7)||t>19?1:0,push:cy(5.8,8.2),mouth:t<.75?1:cy(8.3,9.4)||cy(10,12)?.9:cy(15,17)?1:.15,wide:cy(8.3,12)||cy(15,17.2)?1:0,derp:1,
  sqy:wob(t,1.25,.2)+wob(t,3,.18)+wob(t,17.5,.06),sway:cy(5.7,8.2)?Math.sin(rt*37)*.05:0};
  if(t>11.8&&t<12.2)p.y=Math.sin((t-11.8)/.4*3.1416)*.4;pose(A,t,p)}
 // B : cône
 {let p={x:kf(t,[[1.9,-5],[2.6,-2.3,'l'],[3.3,-2.45],[4,.86,'i'],[4.95,.86],[5.35,.12],[8.3,.12],[9.1,-.75],[16.75,-.75],[17.05,.55],[18.1,.55],[18.8,.84,'i'],[18.95,.84],[19.4,-.6,'o']]),
  z:kf(t,[[0,-.3],[5.2,-.3],[5.6,-.45],[8.3,-.45],[9.1,-1.95],[17.9,-1.95],[18.7,-.95]]),
  y:kf(t,[[3.55,0],[3.98,.6,'o'],[4.25,.6],[4.95,0,'i']]),
  flat:kf(t,[[3.96,0],[4.02,1,'l'],[4.95,.95],[5.2,0],[18.78,0],[18.84,1,'l'],[18.96,.9],[19.12,0]]),
  tilt:kf(t,[[3.3,0],[3.5,-.3],[3.95,-.5],[4,0],[5.5,0],[5.7,-.42],[8.2,-.42],[8.35,0],[18.95,0],[19.4,1.5,'i']]),
  yaw:kf(t,[[2.55,-.35],[2.75,CAMY],[3.15,CAMY],[3.3,-.35],[4,-.25],[8.2,-.3],[8.45,-3.1],[9.5,-2.6],[9.9,-1],[12,-1],[12.3,-2.5],[14.8,-1],[17,-.8],[17.15,-2.4],[17.5,CAMY],[17.95,CAMY],[18.1,-.3]]),
  run:cy(1.9,2.6)||cy(3.3,3.98)||cy(5.35,8.25)||cy(8.5,9.1)||cy(16.75,17.05)||cy(18.1,18.8)?1:0,arm:cy(3.4,5)?1.9:cy(5.5,8.2)||cy(18.1,19)?1:cy(10,11.5)?1.9:.05,
  dizzy:cy(4.1,5.3)||t>19.05?1:0,push:cy(5.8,8.2),mouth:cy(3.4,4.1)||cy(8.3,9.4)||cy(10,12)||cy(15,17)?1:.2,wide:cy(8.3,12)||cy(15,17.2)?1:0,derp:.8,
  up:cy(2.75,3.2)?.12:0,sqy:wob(t,2.6,.12)+wob(t,4.95,.22)+(cy(2.9,3.3)?-.14*Math.sin((t-2.9)/.4*3.14):0),sway:cy(5.7,8.2)?Math.sin(rt*33+2)*.05:0};
  if(t>11.8&&t<12.2)p.y=Math.sin((t-11.8)/.4*3.1416)*.4;pose(B,t,p)}
 // C : le gros
 {let p={x:kf(t,[[8.2,-7],[9.5,-2.5,'l'],[9.95,-2.7],[10.6,.74,'i'],[11.15,.74],[11.8,-1.0],[16.9,-1.0],[17.3,-2.4],[18.15,-2.55],[18.8,.74,'i'],[18.98,.74],[19.6,-.9,'o']]),z:kf(t,[[10.6,0],[11.15,0],[11.8,-.5],[16.9,-.5],[17.3,0]]),
  flat:kf(t,[[10.55,0],[10.62,1.12,'l'],[11.15,1.05],[11.4,0],[18.76,0],[18.83,1.1,'l'],[18.98,1],[19.2,0]]),
  tilt:kf(t,[[11.2,0],[11.8,1.52,'i'],[16.75,1.52],[17.15,0],[18.98,0],[19.55,1.52,'i']]),
  yaw:kf(t,[[9.35,-.35],[9.5,CAMY],[9.85,CAMY],[10,-.35],[10.6,-.12],[11.2,-.25],[17.1,-.4],[17.45,CAMY],[17.95,CAMY],[18.1,-.2]]),rate:cy(8,9.6)?9.5:20,
  run:cy(8,9.5)||cy(10,10.58)||cy(18.12,18.8)?1:0,arm:cy(10,11.3)||cy(18.1,19)?1.75:.1,dizzy:cy(10.7,16.7)||t>19.1?1:0,mouth:cy(10,10.7)||cy(18.1,18.9)?1:.1,derp:1.2,
  sqy:wob(t,9.5,.1)+wob(t,11.8,.14)+(cy(9.75,10.05)?-.16*Math.sin((t-9.75)/.3*3.14):0)};pose(C,t,p,1.3);C.root.visible=t>8.15}
 // porte et canard
 const push=cy(5.7,8.2)?Math.sin(rt*70)*.008:0;let a=kf(t,[[15,0],[15.7,1.75],[16.35,1.75],[16.7,0,'i']]);
 let k=0;for(const[h]of HITS)if(t>h)k+=.05*Math.exp(-(t-h)*9)*Math.sin((t-h)*60);door.rotation.y=-a+(a==0?push+k*.6:0);
 const hx=DX-1.62*Math.sin(a)-.17*Math.cos(a),hz=-.9+1.62*Math.cos(a)-.17*Math.sin(a);
 let x=kf(t,[[12.4,-4.9],[13.8,.35,'l']]),z=.72,y=0,yw=-.1,w=cy(12.4,13.8),tl=0;
 if(t>=13.8&&t<14.8){x=.3;z=.62;yw=0;tl=kf(t,[[13.9,0],[14.2,.4],[14.65,.4],[14.8,0]])}
 if(t>=14.8&&t<15.75){const u=sm((t-14.8)/.18);x=lp(.35,hx-.42,u);z=lp(.72,hz,u);y=.55*u;yw=-0;tl=.15*Math.sin(t*20);yw=lp(0,a,1)}
 if(t>=15.75){x=kf(t,[[15.75,-.85],[15.95,-.35],[16.4,1.5,'l'],[17,2.7,'l']]);z=kf(t,[[15.75,-1.15],[16.05,0],[16.6,0],[17,.5]]);y=kf(t,[[15.75,.5],[15.9,0,'i']]);w=cy(15.9,17);yw=kf(t,[[15.75,-.6],[16.1,0],[17,0],[17.2,-1.75]])}
 duck.position.set(x,y,z);duck.rotation.y=yw;duck.visible=t>12.4;const ph=t*24;dB.rotation.set(w?Math.sin(ph)*.16:0,0,tl);dB.position.y=w?Math.abs(Math.sin(ph))*.04:0;dF.forEach((g,i)=>g.rotation.z=w||cy(14.8,15.75)?Math.sin(ph+i*3.14)*.8:0);duck.scale.setScalar(1.15);
 clouds.forEach((c,i)=>c.position.x=-14+i*6+t*.12);
 // poussière
 const D=[[.72,.9,1.2,.35,.9],[1.25,-1.4,.15,.35,1],[4.02,.9,1.9,-.3,.9],[4.95,.6,.1,-.3,.7],[10.62,.8,1.5,0,2],[11.8,-2.2,.2,-.5,2.2],[18.82,.8,1.4,0,2],[19.5,-1.6,.2,0,2]];puffs.forEach(m=>m.visible=false);
 for(const[q,X,Y,Z,s]of D){const l=(t-q)/.55;if(l>0&&l<1)puffs.forEach((m,i)=>{const n=i/26*6.283,r=(.25+1-(1-l)**2)*s*(.6+.5*rnd(i));m.visible=true;Y<.5?m.position.set(X+Math.cos(n)*r,Y+l*.3*rnd(i+9),Z+Math.sin(n)*r):m.position.set(X-.25*rnd(i+2)*s,Math.max(.1,Y+Math.sin(n)*r*.8),Z+Math.cos(n)*r*.8);m.scale.setScalar(.1*s**.5*Math.sin(3.1416*Math.sqrt(l)));m.material.opacity=1})}}
const c=document.getElementById('o').getContext('2d',{willReadFrequently:true});
const pop=(t,a)=>{const u=cl((t-a)/.2);return u<1?lp(.4,1,1-(1-u)**3)+.2*Math.sin(u*3.14):1};
function text(s,y,z,col='#fff',k=1,rot=0,x=W/2){c.save();c.translate(x,y);c.rotate(rot);c.scale(k,k);c.font=z+'px Anton';c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';c.lineWidth=z*.18;c.strokeStyle='#1b1430';c.strokeText(s,0,0);c.fillStyle=col;c.fillText(s,0,0);c.restore()}
const V=new T.Vector3(),EDGE={A:'#2f8dff',B:'#f2a900',C:'#ff5fa5',D:'#ff8c1a'};
function bubble(){if(!talk)return;const{who,s,u,d}=talk,o={A,B,C}[who];
 (o?o.eyes[0]:dB).getWorldPosition(V);const low=o&&o.tilt.rotation.z>.8;V.y+=who=='C'?(low?.6:.78):who=='D'?.95:low?.45:who=='A'?.62:.85;V.project(cam);
 const hx=cl((V.x*.5+.5)*W,120,W-120),hy=(.5-V.y*.5)*H;
 c.font='600 74px Fredoka';const L=[''];for(const w of s.replace(/ ([?!])/g,'\u00a0$1').split(' ')){const n=(L.at(-1)+' '+w).trim();if(c.measureText(n).width>620&&L.at(-1))L.push(w);else L[L.length-1]=n}
 const w=Math.max(...L.map(l=>c.measureText(l).width))+100,h=L.length*84+62,ty=hT==6.9?590:who=='D'&&hT==20.9?760:cl(hy,h+330,1500),x=cl(hx,w/2+50,W-w/2-90),y=ty-55-h;
 const k=pop(u,0)*(u>d-.1?(d-u)/.1:1);c.save();c.translate(hx,ty);c.scale(k,k);c.translate(-hx,-ty);
 const shape=()=>{const l=x-w/2,r=x+w/2,b=y+h,q=48,a=cl(hx,l+q+35,r-q-35);c.beginPath();c.moveTo(l+q,y);c.arcTo(r,y,r,b,q);c.arcTo(r,b,l,b,q);c.lineTo(a+32,b);c.lineTo(hx,ty);c.lineTo(a-32,b);c.arcTo(l,b,l,y,q);c.arcTo(l,y,r,y,q);c.closePath()};
 c.lineJoin='round';shape();c.shadowColor='rgba(20,15,50,.3)';c.shadowBlur=24;c.shadowOffsetY=10;c.lineWidth=20;c.strokeStyle=EDGE[who];c.stroke();c.shadowColor='transparent';c.fillStyle='#fff';c.fill();
 c.fillStyle='#1b1430';c.textAlign='center';c.textBaseline='middle';L.forEach((l,i)=>c.fillText(l,x,y+31+42+i*84+3));c.restore()}
window.TOT=TOT;window.dbg={R,S};
window.draw=f=>{const t=clock(f/FPS);world(t);if(hold)world(t);camera(t);R.render(S,cam);c.drawImage(R.domElement,0,0,W,H);
 const cap=(a,b,s,y,z,col,rot)=>{if(!hold&&t>=a&&t<b)text(s,y,z,col,a==0?1:pop(t,a),rot)};
 cap(0,2.2,'3 CERVEAUX.',300,150);cap(0,2.2,'1 PORTE.',475,165,'#ffd84a');
 cap(5.7,6.85,'PLUS FORT !!',330,165,'#ffd84a',-.05);cap(8.5,9.6,'LE SPÉCIALISTE',330,150,'#ff8fc0');cap(12.6,13.8,'UN CANARD',330,150);
 for(const[h,s,x,y,z]of[[.7,'BONK !',780,690,130],[4,'SPLAT !',780,600,130],[10.6,'BOUM !!',620,500,200],[18.8,'BONK !',740,520,170]])if(t>=h&&t<h+.6)text(s,y,z,'#ff4a3d',pop(t,h),.12,x);
 if(t>=10.6&&t<10.7){c.fillStyle='rgba(255,255,255,.7)';c.fillRect(0,0,W,H)}
 bubble();return document.getElementById('o').toDataURL('image/jpeg',.94)};
window.ready=true;
