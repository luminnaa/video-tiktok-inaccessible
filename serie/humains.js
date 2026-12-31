// Personnages humains 2D : trait d'encre, aplats, ombres franches. Unité : tête d'environ 200 px de large.
import {X,TAU,PI,sin,cos,abs,min,max,cl,mix,S,hz,hex,lg,rg,el,rr,po,chemin,forme,trait,lum,dans,ici,texte} from './outils.js';
export const INK='#1c1430';
export const enc=(p,f,{w=5,k=1,c=INK,ferme=true}={})=>{chemin(p,ferme,k);if(f){X.fillStyle=f;X.fill()}if(w){X.lineWidth=w;X.lineJoin=X.lineCap='round';X.strokeStyle=c;X.stroke()}};
const decoupe=(p,k,fn)=>dans(()=>chemin(p,true,k),fn);
export const PERSOS={
 ines:{peau:'#c98a62',ombre:'#a3643f',joue:'#d8735a',levre:'#a8433f',cheveux:'#2c1b24',reflet:'#573347',iris:'#5a3418',sourcil:'#24161c',ep:168,cou:33,fem:1,haut:'#2f8f6b',hautO:'#1f6a50',bas:'#2f3a63',basO:'#222a4a',mach:.95},
 theo:{peau:'#f2c6a2',ombre:'#d39a78',joue:'#ee9a86',levre:'#c4685c',cheveux:'#c8692c',reflet:'#eb9447',iris:'#3f7f8f',sourcil:'#a04e1e',ep:196,cou:40,haut:'#f0b429',hautO:'#c98612',bas:'#4a5568',basO:'#363f4f',mach:1},
 malik:{peau:'#7c4b33',ombre:'#5a3222',joue:'#94513c',levre:'#6a322c',cheveux:'#17121b',reflet:'#33283a',iris:'#3a2115',sourcil:'#120d14',ep:206,cou:44,haut:'#3f6fb5',hautO:'#2c4f8a',bas:'#2b2b38',basO:'#1d1d28',mach:1.04},
 michel:{peau:'#e8bd9e',ombre:'#c08f74',joue:'#dd8f7c',levre:'#b06a5c',cheveux:'#aeb0ba',reflet:'#dcdde4',iris:'#6d86a0',sourcil:'#85868f',ep:190,cou:41,haut:'#8c2f3d',hautO:'#661f2c',bas:'#4d4238',basO:'#3a3129',mach:1.03},
 sam:{peau:'#dca377',ombre:'#b57a52',joue:'#d97c62',levre:'#a9543f',cheveux:'#3a2418',reflet:'#5d3d2a',iris:'#4a5a2c',sourcil:'#2e1b12',ep:190,cou:39,haut:'#f26a2e',hautO:'#bf4715',bas:'#33343f',basO:'#24252e',mach:.97}};
/* tête. f : tournée (-1 gauche, 1 droite) ; v : baissée/levée ; o ouverture des yeux ; lx,ly regard ; sa angle et sh hauteur des sourcils ; b bouche ouverte ; l largeur ; sm sourire */
export function tete(n,q={}){const C=PERSOS[n],{f=0,v=0,o=1,lx=0,ly=0,sa=0,sh=0,b=0,l=1,sm=0,rot=0,larme=0,froid=0}=q,a=abs(f),d=f<0?-1:1,F=C.fem;X.save();X.rotate(rot);
 const px=x=>{const loin=x*d>0;return x*(loin?1-.20*a:1-.02*a)+f*13},J=C.mach;
 const vis=[[0,-128],[-62,-112],[-93,-60],[-91,8],[F?-76:-80*J,66],[F?-44:-56*J,108],[F?-16:-26*J,F?130:128],[F?16:26*J,F?130:128],[F?44:56*J,108],[F?76:80*J,66],[91,8],[93,-60],[62,-112]].map(p=>[px(p[0]),p[1]+v*5]);
 // cheveux arrière
 if(n=='ines'){const m=[];for(let i=0;i<22;i++){const t=PI*.80+i/21*PI*1.40,r=1+.07*sin(i*2.7);m.push([cos(t)*158*r-f*10,sin(t)*165*r-18])}m.push([92-f*14,150],[40,120],[-40,120],[-92-f*14,150]);enc(m,C.cheveux);for(let i=0;i<9;i++){const t=PI*(.95+i*.13);trait([[cos(t)*118-f*8,sin(t)*122-20],[cos(t+.12)*136-f*8,sin(t+.12)*140-20],[cos(t+.05)*150-f*8,sin(t+.05)*152-20]],7,C.reflet)}}
 // oreilles
 for(const s of[-1,1]){if(s*f>.42)continue;const x=px(s*92)-f*8;enc([[x,-24],[x+s*20,-32],[x+s*27,-6],[x+s*17,24],[x,30]],C.peau);trait([[x+s*6,-14],[x+s*17,-14],[x+s*12,10]],4,C.ombre);if(n=='ines'){X.lineWidth=6;X.strokeStyle='#f2c14e';X.beginPath();X.arc(x+s*12,50,19,0,TAU);X.stroke()}}
 enc(vis,C.peau);
 decoupe(vis,1,()=>{ // ombre franche d'un côté + sous les cheveux
  X.fillStyle=C.ombre;const e=-d*(a>.12?1:1);X.beginPath();X.moveTo(px(e*48),-140);X.bezierCurveTo(px(e*70),-40,px(e*78),20,px(e*34),140);X.lineTo(e*160,140);X.lineTo(e*160,-140);X.fill();
  X.globalAlpha=.42;el(px(-50)+f*24,46,26,15,C.joue);el(px(50)+f*24,46,26,15,C.joue);X.globalAlpha=1;
  if(n=='theo'){X.globalAlpha=.26;forme([[-80,46],[-40,92],[0,84],[40,92],[80,46],[60,120],[0,140],[-60,120]].map(p=>[px(p[0])+f*8,p[1]]),'#a85a2c');X.globalAlpha=1;for(let i=0;i<8;i++)el(px((i%4-1.5)*30)+f*26,28+(i>3?10:0)+hz(i)*8,3,3,'#c98256')}
  if(n=='malik')forme([[-92,20],[-74,40],[-58,74],[-26,66],[0,62],[26,66],[58,74],[74,40],[92,20],[96,150],[-96,150]].map(p=>[px(p[0])+f*8,p[1]]),C.cheveux);
  if(n=='malik')forme([[-24,86],[0,80],[24,86],[18,106],[-18,106]].map(p=>[px(p[0])+f*20,p[1]]),C.ombre)});
 const g=f*27,y0=v*13;X.save();X.translate(g,y0);
 // nez
 const nx=f*15+(a<.1?0:0);if(n=='michel')enc([[nx-17+f*6,28],[nx+f*12,2],[nx+17+f*6,28],[nx+f*8,39]],hex(C.peau,C.joue,.35),{w:0});trait(a<.18?[[-12,33],[-4,39],[5,39],[12,33]]:[[nx*.2,-14],[nx+d*13,28],[nx+d*2,38],[nx-d*13,34]],5,hex(C.ombre,INK,.38),a<.18?1:.7);
 // yeux
 for(const s of[-1,1]){const lo=s*d>0?1-.24*a:1,x=s*43*(s*d>0?1-.10*a:1),w=25*lo*(F?1.06:.96),h=(F?19:16)*o;
  if(o<.16)trait([[x-w,0],[x,8],[x+w,0]],6.5,INK);
  else{const p=[[x-w,3],[x-w*.45,-h*.86],[x+w*.35,-h*.92],[x+w,s>0?-1:2],[x+w*.45,h*.62],[x-w*.45,h*.66]];forme(p,'#fffdf8',1);decoupe(p,1,()=>{const ix=x+lx*w*.46,iy=-1+ly*8,r=14;el(ix,iy,r*lo+.5,r,C.iris);el(ix,iy,r*.56*lo,r*.58,'#120b18');el(ix-r*.36,iy-r*.42,4.4,4.4,'#fff');X.fillStyle='rgba(50,30,80,.22)';X.fillRect(x-w-4,-h-4,w*2+8,h*.52)});
   trait([[x-w-1,3],[x-w*.45,-h*.88],[x+w*.35,-h*.94],[x+w+1,s>0?-1:2]],F?8:6.5,INK);trait([[x-w*.5,h*.7],[x,h*.78],[x+w*.5,h*.66]],2.6,hex(C.ombre,INK,.3));if(F){trait([[x+s*w*.98,-1],[x+s*(w+13),-10]],5,INK);trait([[x+s*w*.8,-h*.55],[x+s*(w+8),-h*.55-12]],4,INK)}
   if(n=='michel'){trait([[x-w*.7,h+8],[x,h+13],[x+w*.7,h+7]],3.5,C.ombre);trait([[x+s*(w+4),2],[x+s*(w+15),-3]],3,C.ombre);trait([[x+s*(w+4),8],[x+s*(w+14),10]],3,C.ombre)}}
  ici(x,-34-sh*11-(F?2:0),s*sa*.5,1,1,()=>{const e=n=='michel'?14:F?8:12;forme([[-s*25*lo,3],[-s*21*lo,-e*.62],[s*6*lo,-e],[s*29*lo,1],[s*5*lo,-1]],C.sourcil,.8)});
  if(larme&&s*d<0)forme([[x,18],[x+6,34+larme*20],[x,42+larme*20],[x-6,34+larme*20]],'#a8dcff')}
 // bouche
 const by=72,bw=(F?27:30)*l*(1-.12*a),bx=f*5,h=b*34;if(h<3.5){trait([[bx-bw,by-sm*9],[bx-bw*.4,by+sm*3],[bx+bw*.4,by+sm*3],[bx+bw,by-sm*9]],5.5,hex(C.levre,INK,.55));trait([[bx-9,by+15],[bx+9,by+15]],4,C.ombre)}
 else{const m=[[bx-bw,by-sm*8],[bx-bw*.42,by-8-h*.10],[bx+bw*.42,by-8-h*.10],[bx+bw,by-sm*8],[bx+bw*.60,by+h*.72],[bx,by+h*.95],[bx-bw*.60,by+h*.72]];forme(m,'#3a0f1e',1);decoupe(m,1,()=>{rr(bx-bw*.74,by-15-h*.1,bw*1.48,11+h*.24,4,'#fff');el(bx,by+h*.95,bw*.58,h*.42,'#d3606a')});enc(m,null,{w:F?6:5,c:hex(C.levre,INK,.45)})}
 if(n=='michel'){const u=-h*.12;enc([[bx-48,by+8+u],[bx-34,by-18+u],[bx-8,by-23+u],[bx,by-17+u],[bx+8,by-23+u],[bx+34,by-18+u],[bx+48,by+8+u],[bx+24,by-1+u],[bx,by-5+u],[bx-24,by-1+u]],C.cheveux,{w:4.5});trait([[bx-26,by-10+u],[bx-10,by-13+u]],3.5,C.reflet);trait([[bx-62,by-26],[bx-56,by+4]],3.5,C.ombre);trait([[bx+62,by-26],[bx+56,by+4]],3.5,C.ombre)}
 X.restore();
 // cheveux avant
 const ch=(p,k=1)=>enc(p.map(z=>[z[0]*(z[0]*d>0?1-.10*a:1)+f*(z[2]??14),z[1]]),C.cheveux,{k}),rf=(p,w=7)=>trait(p.map(z=>[z[0]+f*18,z[1]]),w,C.reflet);
 if(n=='ines'){ch([[-104,18],[-112,-60],[-84,-132],[-20,-160],[50,-154],[100,-112],[112,-40],[104,18],[90,-28],[76,-66],[40,-78],[6,-92],[-30,-70],[-66,-60],[-88,-24]]);rf([[-60,-122],[-22,-140],[14,-138]]);rf([[-84,-90],[-66,-108]]);rf([[52,-134],[80,-108]]);for(const s of[-1,1])if(s*f<.6)enc([[s*96+f*10,-20],[s*118+f*4,14],[s*108,52],[s*124,86],[s*96,96],[s*92+f*4,40]],C.cheveux)}
 if(n=='theo'){ch([[-100,-8],[-106,-70],[-92,-122],[-104,-146],[-62,-146],[-50,-176],[-8,-158],[26,-184],[48,-154],[92,-154],[86,-126],[108,-96],[100,-8],[88,-40],[82,-72],[56,-60],[40,-84],[14,-60],[-10,-86],[-34,-58],[-58,-80],[-84,-44]],.8);rf([[-64,-116],[-40,-136],[-14,-132]]);rf([[24,-144],[52,-130]]);rf([[70,-112],[80,-94]])}
 if(n=='malik'){ch([[-95,-14],[-98,-72],[-84,-122],[-40,-148],[0,-154],[40,-148],[84,-122],[98,-72],[95,-14],[86,-46],[74,-78],[40,-90],[0,-92],[-40,-90],[-74,-78],[-86,-46]]);for(let i=0;i<34;i++){const x=(hz(i)-.5)*160,y=-144+hz(i+50)*44+abs(x)*.22;el(x+f*16,y,3.4,3.4,C.reflet)}}
 if(n=='sam'){ch([[-90,-30],[-92,-72],[-60,-92],[-20,-78],[14,-94],[52,-78],[88,-86],[92,-30],[84,-52],[40,-62],[0,-58],[-44,-64],[-82,-50]]);for(const s of[-1,1])if(s*f<.5)trait([[s*94+f*6,-20],[s*88+f*8,60],[s*40+f*14,132],[f*16,140]],9,'#23202e');enc([[-116+f*10,-34],[-122+f*10,-96],[-92+f*10,-168],[0+f*10,-200],[92+f*10,-168],[122+f*10,-96],[116+f*10,-34],[96+f*14,-66],[50+f*18,-88],[0+f*20,-93],[-50+f*18,-88],[-96+f*14,-66]],'#e2352f');trait([[-104+f*12,-62],[-50+f*18,-98],[0+f*20,-104],[50+f*18,-98],[104+f*12,-62]],12,'#fff');trait([[-76+f*10,-142],[-34+f*10,-172]],10,'#ff8d7a');ici(f*24,-140,0,1,1,()=>{el(0,0,27,27,'#fff');forme([[-15,-11],[15,-11],[0,17]],'#f0b429',.2);el(-4,-5,3.5,3.5,'#d9402f');el(5,-3,3.5,3.5,'#d9402f')})}
 if(n=='michel'){ch([[-97,4],[-104,-50],[-96,-104],[-58,-142],[10,-156],[72,-136],[100,-92],[103,-44],[97,4],[88,-34],[82,-74],[52,-98],[8,-104],[-36,-92],[-70,-108],[-84,-70],[-88,-32]]);rf([[-58,-116],[-10,-134],[44,-126]]);rf([[-40,-104],[4,-118],[60,-108]],5);for(let i=0;i<2;i++)trait([[-32+f*24,-62-i*15],[0+f*26,-66-i*15],[32+f*24,-62-i*15]],3.5,C.ombre)}
 X.restore()}
const lim=(p,w,f,w2)=>{X.lineCap=X.lineJoin='round';const t=(e,c)=>{X.strokeStyle=c;X.lineWidth=w+e;X.beginPath();X.moveTo(...p[0]);X.lineTo(...p[1]);X.stroke();X.lineWidth=(w2??w)+e;X.beginPath();X.moveTo(...p[1]);X.lineTo(...p[2]);X.stroke()};t(10,INK);t(0,f)};
export function main(x,y,r,c,om,g='repos',s=1){ici(x,y,r,s*1.0,1.0,()=>{const D={repos:[[-13,34,4],[-2,42,1],[10,40,-1],[20,32,-3]],point:[[-12,20,4],[0,20,1],[10,18,0],[19,64,0]],ouvert:[[-24,46,-7],[-7,56,-2],[10,55,3],[26,44,9]],poing:[[-13,14,3],[-3,16,0],[8,16,0],[18,13,-2]]}[g],P=g=='poing'||g=='point'?[-30,18]:[-38,22];const T=(e,k)=>{X.lineCap='round';X.strokeStyle=k;X.lineWidth=13+e;for(const [u,l,b] of D){X.beginPath();X.moveTo(u*.8,6);X.quadraticCurveTo(u,l*.5,u+b,l);X.stroke()}X.lineWidth=14+e;X.beginPath();X.moveTo(-14,-4);X.quadraticCurveTo(-30,2,P[0],P[1]);X.stroke();X.beginPath();X.ellipse(1,0,23+e/2,23+e/2,0,0,TAU);X.fillStyle=k;X.fill()};T(9,INK);T(0,c);X.strokeStyle=om;X.lineWidth=3;for(const u of[-6,4,13]){X.beginPath();X.moveTo(u,16);X.lineTo(u+1,26);X.stroke()}})}
export function bras(s,x0,y0,x1,y1,l1,l2,pli){const dx=x1-x0,dy=y1-y0,D=min(Math.hypot(dx,dy),l1+l2-1)||1,a=Math.atan2(dy,dx),c=cl((l1*l1+D*D-l2*l2)/(2*l1*D),-1,1),e=a+Math.acos(c)*pli;return[[x0,y0],[x0+cos(e)*l1,y0+sin(e)*l1],[x0+cos(a)*D,y0+sin(a)*D]]}
/* corps entier. Origine : base du cou. g,d : mains [x,y,pli,geste,rotation]. jambes : 'debout' | 'assis' | null */
export function humain(n,o={}){const {x=0,y=0,s=1,pen=0,t=0,tete:T={},g,d,jambes='debout',resp=1,avant,flip=1,pas=0}=o,C=PERSOS[n],E=C.ep,F=C.fem,f=T.f||0;ici(x,y,pen,s*flip,s,()=>{const r=resp*sin(t*2.2+E)*2.5,hk=F?.86:.82;
 const M=k=>k||null,G=M(g)||[-E*1.12,430,1,'repos',.1],R=M(d)||[E*1.12,430,-1,'repos',-.1];
 const br=(sd,m)=>{const e=[sd*(E-34),62+r],p=bras(sd,e[0],e[1],m[0],m[1],206,196,m[2]||-sd),w=F?58:70;const pull=n!='malik'||1;lim(p,w,C.haut,w*.84);X.strokeStyle=C.hautO;X.lineWidth=w*.3;X.lineCap='round';X.beginPath();X.moveTo(p[0][0]+w*.24,p[0][1]+20);X.lineTo(p[1][0]+w*.22,p[1][1]);X.lineTo(p[2][0]+w*.2,p[2][1]-6);X.stroke();const a=Math.atan2(p[2][1]-p[1][1],p[2][0]-p[1][0])-PI/2+(m[4]||0);const hx=p[2][0]-sin(a-(m[4]||0))*24,hy=p[2][1]+cos(a-(m[4]||0))*24;main(hx,hy,a,C.peau,C.ombre,m[3]||'repos',sd);ici(p[2][0],p[2][1],a-(m[4]||0),1,1,()=>{rr(-w*.43-5,-16,w*.86+10,30,10,INK);rr(-w*.43,-11,w*.86,20,7,n=='michel'?'#f3efe6':C.hautO)})};
 if(jambes=='debout'){const L=640;for(const sd of[-1,1]){const q=sd*pas;const p=[[sd*52,500],[sd*60+q*30,500+L*.5],[sd*62+q*70,500+L-abs(q)*10]];lim(p,F?96:104,C.bas,F?70:80);trait([[sd*70,540],[sd*76+q*30,500+L*.5],[sd*76+q*66,470+L]],20,C.basO);enc([[p[2][0]-44,p[2][1]+6],[p[2][0]-34,p[2][1]-18],[p[2][0]+34,p[2][1]-18],[p[2][0]+46+f*30,p[2][1]+16],[p[2][0]+44+f*30,p[2][1]+38],[p[2][0]-46+f*20,p[2][1]+38]],n=='michel'?'#5a3a28':'#f4f1ea')}}
 const dev=m=>m[5]??(m[3]!='repos'&&abs(m[0])<E*1.02);if(!dev(G))br(-1,G);if(!dev(R))br(1,R);
 // torse
 const to=[[-C.cou-18,6+r*.4],[-E*.66,26+r],[-E,74+r],[-E*hk*1.0,220],[-E*(F?.70:.80),350],[-E*(F?.76:.79),470],[-E*(F?.77:.78),520],[0,532],[E*(F?.77:.78),520],[E*(F?.76:.79),470],[E*(F?.70:.80),350],[E*hk,220],[E,74+r],[E*.66,26+r],[C.cou+18,6+r*.4]];
 enc([[-C.cou,-66],[-C.cou-2,-20],[-C.cou-20,22],[0,60],[C.cou+20,22],[C.cou+2,-20],[C.cou,-66]],C.peau);
 decoupe([[-C.cou,-66],[-C.cou-2,-20],[-C.cou-20,22],[0,60],[C.cou+20,22],[C.cou+2,-20],[C.cou,-66]],1,()=>{el(f*16,-58,C.cou+30,58,C.ombre)});
 const col={ines:46,theo:26,malik:30,michel:64,sam:40}[n];const T2=to.slice();T2.splice(15,0,[C.cou*.6,col*.7+r*.4],[0,col+r*.4],[-C.cou*.6,col*.7+r*.4]);enc(T2,C.haut,{k:.9});
 decoupe(T2,.9,()=>{X.fillStyle=C.hautO;X.beginPath();X.moveTo(E*.52,0);X.bezierCurveTo(E*.70,200,E*.34,340,E*.46,540);X.lineTo(E*1.3,540);X.lineTo(E*1.3,0);X.fill();el(f*22,-26,F?96:108,92,C.hautO);
  if(n=='ines'){trait([[-E*.5,480],[E*.5,480]],5,C.hautO);X.fillStyle='#f6ead0';X.font='92px Anton';X.textAlign='center';X.fillText('75',0,300)}
  if(n=='theo'){enc([[-88,350],[-60,322],[60,322],[88,350],[96,470],[-96,470]],C.haut,{c:C.hautO});for(const q of[-1,1]){trait([[q*22,38],[q*28,130+sin(t*3)*3]],7,'#fff6df')}}
  if(n=='malik'){X.fillStyle='#f2efe8';po([[-46,0],[46,0],[58,540],[-58,540]],'#f2efe8');trait([[-50,10],[-60,540]],6,INK);trait([[50,10],[60,540]],6,INK);for(const q of[-1,1]){enc([[q*82,170],[q*142,170],[q*140,238],[q*112,252],[q*84,238]],C.haut,{c:C.hautO,k:.3})}}
  if(n=='michel'){po([[-62,-10],[62,-10],[20,330],[-20,330]],'#f3efe6');forme([[-15,52],[15,52],[21,190],[0,236],[-21,190]],'#2f4a6d',.5);for(let i=0;i<4;i++)trait([[-17,96+i*36],[17,82+i*36]],5,'#d9b45a');trait([[-70,-6],[-22,330],[-20,540]],6,INK,.5);trait([[70,-6],[22,330],[20,540]],6,INK,.5);for(let i=0;i<3;i++)el(-2,366+i*54,9,9,'#e9d3a0');for(let i=0;i<14;i++)trait([[-190+i*30,30],[-190+i*30,540]],2.5,'rgba(0,0,0,.12)')}});
 if(n=='sam'){trait([[0,40],[2,530]],6,'#fff0');X.fillStyle='#ffe3c7';X.fillRect(-E,196,E*2,40);trait([[0,44],[0,530]],7,INK);for(let i=0;i<14;i++)trait([[-7,70+i*34],[7,70+i*34]],3,'#ffe3c7');ici(-96,130,0,1,1,()=>{el(0,0,34,34,'#fff');texte('75',0,2,34,'#e2352f')})}
 enc(T2,null,{k:.9});
 if(n=='michel'){enc([[-60,-14],[-6,58],[-52,76],[-84,10]],'#f3efe6',{k:.3});enc([[60,-14],[6,58],[52,76],[84,10]],'#f3efe6',{k:.3})}
 if(n=='theo'){enc([[-112,34],[-92,-22],[-50,-30],[-36,18],[0,42],[36,18],[50,-30],[92,-22],[112,34],[56,74],[0,86],[-56,74]],C.haut);trait([[-70,30],[-20,62],[20,62],[70,30]],6,C.hautO)}
 if(n=='sam'){enc([[-60,-6],[-34,-44],[0,-30],[34,-44],[60,-6],[34,58],[0,44],[-34,58]],C.hautO)}
 if(n=='malik'){enc([[-52,-8],[-30,70],[-86,122],[-104,24]],C.haut,{k:.3});enc([[52,-8],[30,70],[86,122],[104,24]],C.haut,{k:.3})}
 if(n=='ines')trait([[-62,14],[-34,42],[0,53],[34,42],[62,14]],10,C.hautO);
 ici(f*9,-158+r*.7,0,1,1,()=>tete(n,T));
 for(const [sd,m] of[[-1,G],[1,R]])if(dev(m)){br(sd,m);const w=F?58:70;ici(sd*(E-34),62+r,0,1,1,()=>{forme([[sd*w*.38,-w*.36],[-sd*w*.2,-w*.62],[-sd*w*.72,-w*.2],[-sd*w*.66,w*.6],[-sd*w*.05,w*.5],[sd*w*.30,w*.05]],C.haut)})}})}
