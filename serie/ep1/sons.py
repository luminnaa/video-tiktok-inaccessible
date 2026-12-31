add(0,tonnerre(2),.35);add(T('brosses'),whoosh(.25),.3);add(T('brosses',.85),whoosh(.3),.25,.5);add(T('brosses',1.4),bell(1568),.10)
add(T('theo1',.35),whoosh(.35),.3)
couper(T('theo1')+PL['theo1']['d']-.35,T('titre',.4),0);add(T('bonsoir',.02),eau(1.05),.30);[add(T('bonsoir',.25+k*.38),tinte(2300+k*300),.08) for k in range(2)]
add(T('bonsoir',1.12),tonnerre(3.2),1.05);add(T('bonsoir',1.12),cuivre((45,48,51),1.1),.35)
add(T('titre',.05),monte(.45),.25);add(T('titre',.5),impact(),.85);add(T('titre',.5),cuivre((33,45,52,57),2),.5)
add(T('cachette'),whoosh(.3),.4);add(T('cachette',.22),pas(120),.3)
[add(T('canape',.2+k*.75),tinte(3100),.05,.1) for k in range(3)];add(F('canape',1),tinte(2000),.06)
add(T('ines1'),whoosh(.2),.25);add(F('malik1',0,.1),bpf(nz(.09),1500,6000)*np.exp(-tt(.09)*40),.10);add(F('malik1',0,.28),bpf(nz(.09),1500,6000)*np.exp(-tt(.09)*40),.10)
add(T('question',.02),eau(.6),.10,.4);couper(F('question',0),A('question',2,-.1),0);[add(F('question',0,.1+k*.3),bpf(nz(.03),2500,7000)*np.exp(-tt(.03)*150),.25) for k in range(2)]
couper(T('toujours'),T('froid'),0,.3);add(T('toujours'),nappe((33,39,45),PL['toujours']['d']),.35);[add(A('toujours',0,.9+k*.27),gres(.22),.22) for k in range(4)]
add(T('froid',.05),whoosh(2.2,300,1500),.05);[add(T('froid',.1+k*.075),bpf(nz(.02),2000,7000)*np.exp(-tt(.02)*200),.10) for k in range(5)]
add(T('bail',.05),papier(.4),.35);add(T('papier'),papier(.35),.4);add(T('papier',1.0),bpf(nz(.6),2500,7000)*np.sin(np.pi*tt(.6)/.6),.16);add(T('papier',1.6),impact(),.35)
add(T('malik2'),whoosh(.25),.2);add(T('photo'),pas(80),.4);couper(F('photo',0),T('vide'),0,.4);add(A('photo',1,-.45),monte(1.0),.35);add(A('photo',1,.52),impact(),.6);add(A('photo',1,.52),cuivre((44,45,51),1.6),.32)
add(A('dessert',0,.45),whoosh(.2),.45);add(A('dessert',0,.55),thud(50),.8);add(F('dessert',0,.1),cuivre((57,60,63,66),.9,1800),.30)
couper(T('vide'),T('tel'),0);add(T('vide',.1),grince(1,240,310),.045,-.3);add(T('vide',1.9),grince(.8,220,280),.03,-.3)
add(T('tel',.02),vibre(.2),.12);add(T('tel',.28),vibre(.2),.12);add(T('message',.02),pas(200),.12);add(T('message',.55),bell(1319,.6),.13);add(T('message',.67),bell(1760,.7),.12)
couper(F('message',0,-.3),PL['miroir']['a']+PL['miroir']['d']+1,0);add(F('miroir',0,.1),monte(.85),.35);add(F('miroir',0,.95),tonnerre(3),1.0);add(F('miroir',0,.95),impact(),.7);add(F('miroir',0,.95),cuivre((33,45,51,57),2.2),.5)
for k,m in enumerate((76,75,76,72,69)):add(F('miroir',0,1.35+k*.17),cel(hz(m),1.2),.14)
