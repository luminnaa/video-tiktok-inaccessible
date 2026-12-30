const W=1080,H=1920,FPS=30,DUR=18,N=DUR*FPS;
const EV=[[1.2,'box'],[2.8,'gap'],[4.4,'beam'],[5.6,'box'],[6.8,'beam'],[7.6,'gap'],[8.4,'box'],[9.2,'beam'],[10,'box'],[10.8,'beam'],[11.6,'box']];
const TK=13.6,CUT=16.2,RX=380,ROOF=1180,VIA=11.7,SP=12.8;
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lp=(a,b,u)=>a+(b-a)*u,sm=u=>{u=cl(u);return u*u*(3-2*u)};
const rnd=i=>{const s=Math.sin(i*127.1+11.7)*43758.5453;return s-Math.floor(s)};
const SUB=8,T=[[0,0,0]];
for(let i=1;i<=(DUR+4)*FPS*SUB;i++){const t=i/FPS/SUB,k=cl(t/12),s=t<TK?1:lp(1,.2,sm((t-TK)/.25)),d=1/FPS/SUB,p=T[i-1];
 T.push([p[0]+(640+520*k)*s*d,p[1]+(1500+2000*k)*s*d,p[2]+(2.5+1.1*k)*6.283*d]);}
const at=(t,j)=>{const x=cl(t,0,DUR+3.9)*FPS*SUB,i=Math.floor(x);return lp(T[i][j],T[i+1][j],x-i)};
const R=t=>at(t,0),G=t=>at(t,1);
const dur=t=>t<7?.66:.54;
// pose: torso lean, [thigh,knee]x2, [arm,elbow]x2
function runPose(p){const L=q=>[.2+.85*Math.sin(q),.25+1.3*Math.max(0,Math.cos(q))],A=q=>[-.95*Math.sin(q)-.1,1.45];
 return [.24,...L(p),...L(p+Math.PI),...A(p),...A(p+Math.PI)]}
const JUMP=[.15,1.25,1.0,-.75,.7,2.3,.4,-1.5,-.3],SLIDE=[-1.12,1.42,.05,1.75,1.15,-.9,.2,1.5,.6],REACH=[.75,-.35,.5,-.95,.6,1.75,.05,2.1,.1],COIL=[.4,1.3,1.5,.3,1.2,-1.6,.2,-1.2,.2];
const mix=(a,b,w)=>a.map((v,i)=>lp(v,b[i],w));
function solve(P,x,feetY){const d=(o,a,l)=>[o[0]+Math.sin(a)*l,o[1]+Math.cos(a)*l],h=[0,0];
 const leg=(a,k)=>{const n=d(h,a,66),f=d(n,a-k,66);return[h,n,f,d(f,a-k+1.35,20)]};
 const l1=leg(P[1],P[2]),l2=leg(P[3],P[4]),neck=[Math.sin(P[0])*98,-Math.cos(P[0])*98];
 const sh=[neck[0]*.88,neck[1]*.88],arm=(a,e)=>{const m=d(sh,a,50);return[sh,m,d(m,a+e,50)]};
 const head=[neck[0]+Math.sin(P[0]*.7)*34,neck[1]-Math.cos(P[0]*.7)*34];
 const low=Math.max(...l1.map(q=>q[1]),...l2.map(q=>q[1]),12)+8,o=[x,feetY-low],m=q=>[q[0]+o[0],q[1]+o[1]];
 return{l1:l1.map(m),l2:l2.map(m),a1:arm(P[5],P[6]).map(m),a2:arm(P[7],P[8]).map(m),neck:m(neck),hip:m(h),head:m(head)}}
function runner(t){let P=runPose(at(t,2)),y=ROOF,x=RX,air=0;
 for(const[e,k]of EV){const d=dur(e),u=(t-e)/d+.5;if(k=='beam'){const w=sm((t-e+.34)/.14)*(1-sm((t-e-.12)/.16));P=mix(P,SLIDE,w)}
  else if(u>0&&u<1){const w=sm(u/.2)*(1-sm((u-.8)/.2));P=mix(P,JUMP,w);y-=4*u*(1-u)*(k=='gap'?225:215);air=1}}
 if(t>TK-.12&&t<TK)P=mix(P,COIL,sm((t-TK+.12)/.12));
 if(t>=TK){const u=cl((t-TK)/(CUT-TK));P=mix(COIL,JUMP,sm(u/.18));P=mix(P,REACH,sm((u-.35)/.4));
  P=P.map((v,i)=>v+.07*Math.sin(t*5+i*2));x=lp(RX,560,u);y=ROOF-(980*u*(1-u)*1.0)+300*Math.pow(u,3);air=1}
 return{...solve(P,x,y),x,y,air}}
const END=runner(CUT-.001),HAND=[Math.max(END.a1[2][0],END.a2[2][0])];
let c;
const line=(pts,w,col)=>{c.strokeStyle=col;c.lineWidth=w;c.lineCap=c.lineJoin='round';c.beginPath();pts.forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));c.stroke()};
const rr=(x,y,w,h,r,col)=>{c.fillStyle=col;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()};
const hex=(a,b,u)=>{const f=s=>[1,3,5].map(i=>parseInt(s.slice(i,i+2),16)),A=f(a),B=f(b);return`rgb(${A.map((v,i)=>Math.round(lp(v,B[i],u)))})`};
function ridge(off,base,amp,sc,col,seed){c.fillStyle=col;c.beginPath();c.moveTo(-300,H+800);for(let x=-300;x<=W+700;x+=12){const q=(x+off)/sc;c.lineTo(x,base-amp*(.5+.3*Math.sin(q+seed)+.22*Math.sin(q*2.3+seed*2)+.1*Math.sin(q*5.1)))}c.lineTo(W+700,H+800);c.fill()}
function wagon(x0,x1,col,dk,t){if(x1<-250||x0>W+350)return;const a=Math.max(x0,-700),b=Math.min(x1,W+800),bot=ROOF+300;
 rr(a,ROOF+8,b-a,bot-ROOF-8,10,col);c.save();c.beginPath();c.rect(a,ROOF,b-a,320);c.clip();
 const s=x0>-1e5?x0:-R(t),st=Math.floor((a-s)/150)*150+s;
 for(let x=st;x<b;x+=150){c.fillStyle='rgba(0,0,0,.14)';c.fillRect(x,ROOF+20,9,280);c.fillStyle='rgba(255,255,255,.07)';c.fillRect(x+9,ROOF+20,5,280)}
 for(let x=Math.floor((a-s)/900)*900+s+260;x<b;x+=900){rr(x,ROOF+65,270,225,6,dk);line([[x+15,ROOF+80],[x+255,ROOF+275]],8,col);line([[x+255,ROOF+80],[x+15,ROOF+275]],8,col)}
 c.restore();rr(a-(x0>-700?14:0),ROOF,b-a+(x0>-700?14:0)+(x1<W+800?14:0),24,8,'#2a1f33');c.fillStyle='rgba(255,215,150,.65)';c.fillRect(a,ROOF,b-a,5);
 rr(a+10,bot,b-a-20,26,4,'#1b1424');
 for(let x=Math.floor((a-s)/900)*900+s+90;x<b;x+=(Math.round((x-s-90)/170)%2||0)?730:170){if(x<a+40||x>b-40)continue;c.save();c.translate(x,bot+44);c.rotate(G(t)/44);c.fillStyle='#15101c';c.beginPath();c.arc(0,0,44,0,7);c.fill();line([[-30,0],[30,0]],7,'#6a5870');line([[0,-30],[0,30]],7,'#6a5870');c.restore()}}
function puff(x,y,r,a,col){c.fillStyle=col+a+')';c.beginPath();c.arc(x,y,r,0,7);c.fill()}
function text(s,x,y,size,o={}){c.save();c.translate(x,y);c.rotate(o.rot||0);c.scale(o.sc||1,o.sc||1);c.font=size+'px Anton';c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';c.lineWidth=size*.17;c.strokeStyle='#140d1c';c.strokeText(s,0,0);c.fillStyle=o.col||'#fff';c.fillText(s,0,0);c.restore()}
const pop=(t,a)=>{const u=cl((t-a)/.22);return u<1?lp(.4,1,1-Math.pow(1-u,3))+.18*Math.sin(u*3.14):1};
function draw(f){const t=f/FPS;c.setTransform(1,0,0,1,0,0);
 if(t>=CUT){c.fillStyle='#0b0710';c.fillRect(0,0,W,H);const u=t-CUT;
  if(u>.25)text('PARTIE 2 ?',W/2,850,230,{sc:pop(u,.25)*(1+.02*Math.sin(u*9)),col:'#ffd23f'});
  if(u>.7)text('ABONNE-TOI POUR LA SUITE',W/2,1040,74,{sc:pop(u,.7)});return}
 const k=cl(t/12),r=R(t),g=G(t),me=runner(t),slow=t>=TK?sm((t-TK)/.5):0,dk=cl(t/14);
 let sh=1.5+4*k;for(const[e,q]of EV){const l=t-(q=='beam'?e:e+dur(e)/2);if(l>0&&l<.25)sh+=16*(1-l/.25)}if(t>SP&&t<SP+.4)sh+=24*(1-(t-SP)/.4);sh*=1-.7*slow;
 const wide=sm((t-12)/.7)*(1-slow),z=lp(1+.05*k,.76,wide)*(1-slow)+slow*(1.2+.2*cl((t-TK)/2.6)),fx=lp(lp(W/2,760,wide),me.x+150,slow),fy=lp(ROOF-60,me.y-90,slow);
 const sx=(rnd(f)-.5)*2*sh,sy=(rnd(f+999)-.5)*2*sh;
 const sky=c.createLinearGradient(0,0,0,1350);sky.addColorStop(0,hex('#3c2a78','#150f38',dk));sky.addColorStop(.55,hex('#f0647a','#8a2f74',dk));sky.addColorStop(1,hex('#ffc56b','#ff7a4a',dk));c.fillStyle=sky;c.fillRect(0,0,W,H);
 c.save();c.translate(lp(W/2,W/2,slow)+sx,H/2+sy);c.scale(z,z);c.translate(-fx,-lp(H/2,fy,slow));
 const sun=c.createRadialGradient(760,870,60,760,870,520);sun.addColorStop(0,'rgba(255,240,190,.95)');sun.addColorStop(.28,'rgba(255,220,140,.4)');sun.addColorStop(1,'rgba(255,190,120,0)');c.fillStyle=sun;c.fillRect(-300,100,1800,1500);c.fillStyle='#fff3cf';c.beginPath();c.arc(760,870,120,0,7);c.fill();
 for(let i=0;i<7;i++){const x=((i*330-g*.012*(1+i%3*.4))%2300+2300)%2300-500,y=330+rnd(i)*380;c.fillStyle='rgba(255,220,220,.2)';c.beginPath();c.ellipse(x,y,190,20,0,0,7);c.ellipse(x+70,y-18,110,24,0,0,7);c.fill()}
 ridge(g*.025,1150,330,260,hex('#b0507e','#5a2a68',dk),1);ridge(g*.07,1270,260,190,hex('#7a3a70','#3c1f56',dk),4);
 // void beneath viaduct
 const vx=G(VIA)-g+RX+700;
 if(vx<W+700){const v=c.createLinearGradient(0,1300,0,2300);v.addColorStop(0,hex('#7a3a70','#3c1f56',dk));v.addColorStop(1,'#d9637a');c.fillStyle=v;c.fillRect(Math.max(vx,-400),1330,W+900,1300);ridge(g*.12,1960,200,150,'rgba(60,25,70,.7)',2)}
 if(vx>-400){const b=Math.min(vx,W+400);c.save();c.beginPath();c.moveTo(-400,-200);c.lineTo(b,-200);c.lineTo(b,1575);c.lineTo(b-90,2500);c.lineTo(-400,2500);c.clip();ridge(g*.3,1440,150,120,'#3f2350',7);
  c.fillStyle='#2a1838';c.fillRect(-400,1560,2200,900);for(let i=0;i<26;i++){const p=.6+.4*(i%5)/4,x=((i*211-g*p)%2100+2100)%2100-400,y=1600+(i%13)*30;rr(x,y,120+140*k,5,2,'rgba(255,150,130,.2)')}c.restore()}
 if(vx<W+700){for(let i=0;i<40;i++){const x=vx+60+i*420;if(x<-400||x>W+700)continue;line([[x,1575],[x-50,2600]],30,'#23142f');line([[x+90,1575],[x+140,2600]],30,'#23142f');for(let y=1700;y<2500;y+=200)line([[x-20,y],[x+110,y+130]],12,'#23142f')}}
 c.fillStyle='#171020';c.fillRect(-400,1566,2400,vx<W?46:22);for(let i=0;i<30;i++){const x=((i*80-g)%2400+2400)%2400-400;c.fillStyle='#4b3247';c.fillRect(x,1570,38,12)}c.fillStyle='#c99a8b';c.fillRect(-400,1560,2400,7);
 for(let i=0;i<3;i++){const x=((i*1500-g)%4500+4500)%4500-500;line([[x,1560],[x,560]],20,'rgba(30,16,42,.85)');line([[x-80,620],[x+80,620]],14,'rgba(30,16,42,.85)')}
 // wagons
 const X=e=>R(e)-r+RX,gp=EV.filter(e=>e[1]=='gap').map(e=>X(e[0])),gw=125;
 let back=X(TK)+18,front;{const base=back+lp(50,480,Math.pow(cl((t-SP)/(TK-SP)),1.2));front=base;if(t>=TK){const u=(t-TK)/(CUT-TK);front=lp(RX+498,HAND[0]+34,sm(u));back=lp(RX+18,-500,Math.pow(cl(u*1.2),.8))}}
 const link=(a,b)=>line([[a-10,1500],[b+10,1500]],14,'#15101c');
 link(gp[0]-gw,gp[0]+gw);link(gp[1]-gw,gp[1]+gw);if(t<SP)link(back,back+50);
 wagon(-1e6,gp[0]-gw,'#b5443f','#7d2b33',t);wagon(gp[0]+gw,gp[1]-gw,'#2b8a86','#1b5a62',t);wagon(gp[1]+gw,back,'#d08a35','#94572a',t);wagon(front,front+4000,'#5a55b8','#38347f',t);
 if(t>=SP&&t<SP+.7)for(let i=0;i<26;i++){const a=(t-SP)/.7,q=rnd(i)*6.28;line([[back+25+Math.cos(q)*a*300,1490+Math.sin(q)*a*200+a*a*160],[back+25+Math.cos(q)*a*340,1490+Math.sin(q)*a*230+a*a*160]],6*(1-a)+1,'#ffe27a')}
 for(const[e,q]of EV)if(q=='box'){const x=X(e),h=e>8?135:110;if(x>-300&&x<W+700){rr(x-52,ROOF-h,104,h+4,8,'#3a2a48');rr(x-64,ROOF-h-14,128,24,8,'#e8503a');c.fillStyle='rgba(255,220,160,.5)';c.fillRect(x-60,ROOF-h-13,120,4);for(let i=0;i<3;i++)rr(x-34,ROOF-h+28+i*24,68,9,4,'#1d1428')}}
 // dust
 for(const[e,q]of EV){const l=t-(q=='beam'?e-.2:e+dur(e)/2);if(l>0&&l<.5)for(let i=0;i<9;i++){const x0=q=='beam'?RX+60:RX;puff(x0-l*(500+rnd(i+e*9)*600),ROOF-8-rnd(i*3+e)*90*l*2,(10+rnd(i)*22)*(.5+l*2),.45*(1-l*2),'rgba(255,225,200,')}}
 // runner + scarf
 const blk='#120b1a',m=me,halo='rgba(255,236,205,.55)',limbs=[m.l2,m.a2,[m.hip,m.neck],m.l1,m.a1];
 limbs.forEach(l=>line(l,25,halo));c.fillStyle=halo;c.beginPath();c.arc(...m.head,41,0,7);c.fill();limbs.forEach(l=>line(l,17,blk));c.fillStyle=blk;c.beginPath();c.arc(...m.head,36,0,7);c.fill();
 const sc=[];for(let i=0;i<=9;i++)sc.push([m.neck[0]-i*17,m.neck[1]+4+Math.sin(t*(22-14*slow)-i*.75)*i*3.2-(slow?i*5:0)+i*1.5]);line(sc,19,'#ff3347');line([[m.neck[0]-15,m.neck[1]+2],[m.neck[0]+15,m.neck[1]+4]],23,'#ff3347');
 let warn=0;for(const[e]of EV)if(t>e-.6&&t<e+.05)warn=1;const er=t>12?14:warn?11:8;c.fillStyle='#fff';c.beginPath();c.ellipse(m.head[0]+16,m.head[1]-4,er*.75,er,0,0,7);c.fill();c.fillStyle=blk;c.beginPath();c.arc(m.head[0]+19,m.head[1]-3,4,0,7);c.fill();
 // beams (fixed to ground)
 for(const[e,q]of EV)if(q=='beam'){const x=RX+30+(G(e)-g);if(x>-500&&x<W+500){line([[x,-300],[x,ROOF-460]],12,'#1c1226');const y=ROOF-470,h=335;for(let b=3;b>=0;b--){c.globalAlpha=b?.13:1;const q=x+b*38;rr(q-48,y,96,h,10,'#f4f0ea');c.save();c.beginPath();c.roundRect(q-48,y,96,h,10);c.clip();for(let i=-1;i<6;i++){c.fillStyle='#e02b3c';c.beginPath();c.moveTo(q-48,y+i*90+60);c.lineTo(q+48,y+i*90);c.lineTo(q+48,y+i*90+45);c.lineTo(q-48,y+i*90+105);c.fill()}c.restore()}c.globalAlpha=1}
  if(t>e-.75&&t<e-.2&&Math.floor(t*12)%2==0)text('!',930,ROOF-300,190,{col:'#ff3347'})}
 for(let i=0;i<8;i++){const p=((i*400-g*.62)%3200+3200)%3200-700;for(let j=0;j<4;j++){const X0=p+j*75,Y0=560+rnd(i)*120-(1000-p)*.1+rnd(i*4+j)*50,q=110+rnd(i+j)*60,s=c.createRadialGradient(X0,Y0,0,X0,Y0,q);s.addColorStop(0,'rgba(255,230,235,.16)');s.addColorStop(1,'rgba(255,230,235,0)');c.fillStyle=s;c.fillRect(X0-q,Y0-q,2*q,2*q)}}
 c.restore();
 // speed lines, vignette
 const sl=(.15+.5*k)*(1-slow);for(let i=0;i<16;i++){const y=rnd(i+Math.floor(f/3)*31)*1650+100,x=rnd(i*7+f)*1400-300;c.fillStyle=`rgba(255,255,255,${sl*.4})`;c.fillRect(x,y,150+430*k,3)}
 const v=c.createRadialGradient(W/2,H/2,600,W/2,H/2,1250);v.addColorStop(0,'rgba(10,5,20,0)');v.addColorStop(1,`rgba(10,5,20,${.45+.3*slow})`);c.fillStyle=v;c.fillRect(0,0,W,H);
 if(!slow&&t>=2.3){const km=Math.round((90+230*k*k+30*k)/5)*5;text(km+' KM/H',W/2,250,92,{col:hex('#ffffff','#ff4a3d',k)})}
 if(t<2.3){text("S'IL TOMBE,",W/2,320,150,{sc:f==0?1:pop(t+.2,0)});if(t>.5||f==0)text("C'EST FINI.",W/2,500,170,{sc:f==0?1:pop(t,.5),col:'#ffd23f'})}
 if(t>6&&t<7.3)text('PLUS VITE !',W/2,500,160,{sc:pop(t,6),rot:-.05,col:'#ffd23f'});
 if(t>SP&&t<14.1){text('LE WAGON',W/2,460,150,{sc:pop(t,SP)});text('SE DÉTACHE !',W/2,635,160,{sc:pop(t,SP+.12),col:'#ff4a3d'})}
 const fl=t>=TK&&t<TK+.15?1-(t-TK)/.15:t>CUT-.1?(t-CUT+.1)/.1:0;if(fl){c.fillStyle=`rgba(255,255,255,${fl*.8})`;c.fillRect(0,0,W,H)}}
