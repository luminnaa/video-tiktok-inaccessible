add(0,whoosh(.2),.25);add(A('fantomes',2,-.3),pas(180),.25);add(F('fantomes',2,.08),pz(220,.6),.3);add(F('fantomes',2,.24),pz(165,.8),.3)
add(T('titre',.02),monte(.35),.22);add(T('titre',.45),impact(),.8);add(T('titre',.45),cuivre((33,45,52,57),1.8),.45)
add(A('brosses3',1,-.05),tinte(2900),.12);couper(T('pleure'),T('lecon1'),.15,.8)
for k,m in enumerate((72,76,79,84,83,79,76)):add(T('pleure',.1+k*.42),cel(hz(m),1.8),.14)
for q,f in(('lecon1',0),('lecon2',1),('lecon3',2)):
    add(T(q,.05),bell(988,.9),.16);[add(T(q,.35+k*.11),bpf(nz(.07),2500,8000)*np.hanning(len(tt(.07))),.25) for k in range(5)]
add(T('coince',.1),whoosh(.25,300,1800),.4);add(T('coince',.14),pas(420),.5);[add(T('coince',.55+k*.4),grince(.3,240,420),.05) for k in range(4)]
add(T('bol',.05),sweep(300+500*tt(.9))*np.sin(np.pi*tt(.9)/.9)*.6,.10);z=F('bol',0,-.12);couper(z,T('lecon3'),0);add(z+.22,thud(90),.8);add(z+.18,papier(.7),.45);[add(z+.25+k*.06,tinte(1500+(k*733)%1700),.045,(k%5-2)*.3) for k in range(12)]
c=F('pizza',1,.15);add(A('pizza',1,-.25),sweep(260+420*tt(.7))*np.sin(np.pi*tt(.7)/.7)*.6,.09);couper(c-.1,T('oups')+PL['oups']['d'],0,.4)
def aah():
    d=.95;t=tt(d);f=430+130*np.minimum(1,t*8)+22*np.sin(2*np.pi*8*t)-60*t;x=2*((np.cumsum(f)/sr)%1)-1;return (bpf(x,650,1100)*1.3+bpf(x,1200,1900)*.9+lpf(x,600)*.3)*np.minimum(1,t*40)*np.minimum(1,(d-t)*7)
add(c,aah(),.42,.2);add(c,cuivre((60,63,66,69),.7,2200),.28);add(c+.75,whoosh(.35),.5,.5);[add(c+.8+k*.085,pas(130),.45,.6) for k in range(9)]
[add(T('oups',.05+k*.09),pas(110),.28*(1-k*.05),.7) for k in range(9)];z=F('oups',1,.18);[add(z+k*.2,thud(75-k*8,.4),.9+.15*k,.4) for k in range(3)];add(z+.62,bpf(nz(.3),400,6000)*np.exp(-tt(.3)*14),.7,.4);add(z+.62,thud(42,.6),1.2,.3)
[add(T('canape4',.1+k*.9),bpf(nz(.3),500,2500)*np.sin(np.pi*tt(.3)/.3),.05,-.5) for k in range(3)];add(T('combien'),whoosh(.25),.2)
add(A('cinq',0,.9),bell(1568),.13);couper(F('michel1b',1,-.2),T('marche'),0);add(F('michel1b',1,.08),thud(50),.7)
add(T('bonsoir5',.05),grince(.95,180,300),.06,.2);add(T('bonsoir5',1.12),tonnerre(3),1.05);add(T('bonsoir5',1.12),cuivre((45,48,51),1.1),.35)
add(F('marche',0,.1),pz(196,.6),.35);add(F('marche',0,.3),pz(147,.9),.35)
couper(T('fin'),T('fin')+9,0);
for k,(m,b) in enumerate(((72,48),(76,55),(79,52),(84,55),(83,43),(79,50),(84,48),(88,55),(84,48))):add(A('fin',0,-.2+k*.29),cel(hz(m),1.4),.17,-.2);add(A('fin',0,-.2+k*.29),pz(hz(b),.6),.3)
add(F('fin',0,1.55),impact(),.45);add(F('fin',0,1.6),bell(1047,1.8),.16)
