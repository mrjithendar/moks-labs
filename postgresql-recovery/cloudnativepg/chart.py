#!/usr/bin/env python3
"""The article's figure, from restore.csv only. usage: chart.py <restore.csv> <out.png>"""
import csv, sys, statistics as st
from PIL import Image, ImageDraw, ImageFont
R=[r for r in csv.DictReader(open(sys.argv[1])) if r["outcome"]=="usable"]
S=2; W,H=1200*S,760*S; F="/usr/share/fonts/opentype/inter/Inter-%s.otf"
f=lambda n,w="Regular":ImageFont.truetype(F%w,n*S)
im=Image.new("RGB",(W,H),"#ffffff"); d=ImageDraw.Draw(im); INK,SEC,GRID,BLUE="#191919","#666666","#e6e6e6","#257de0"
t=lambda x,y,s,ft,c=INK,a="la":d.text((x*S,y*S),s,font=ft,fill=c,anchor=a)
sizes=sorted({float(r["size_gb_target"]) for r in R})
def panel(y0,title,sub,key,rows,hi,step):
    t(48,y0,title,f(24,"SemiBold")); t(48,y0+36,sub,f(16),SEC)
    L,RR,top=170,1130,y0+78; bot=top+len(sizes)*88; X=lambda v:L+(RR-L)*v/hi
    for v in range(0,hi+1,step):
        d.line([(X(v)*S,top*S),(X(v)*S,bot*S)],fill=GRID,width=S); t(X(v),bot+8,f"{v} s",f(14),SEC,"ma")
    for i,z in enumerate(sizes):
        y=top+44+i*88; t(L-24,y,f"{z:.0f} GB",f(18,"Medium"),INK,"rm")
        v=sorted(float(r[key]) for r in rows if float(r["size_gb_target"])==z)
        d.line([(X(v[0])*S,y*S),(X(v[-1])*S,y*S)],fill="#b6d5f8",width=4*S)
        put=[]  # dots that would touch are stacked, so every restore can be counted
        for x in v:
            for o in (0,-19,19,-38,38):
                if all((X(x)-a)**2+(o-b)**2>=18**2 for a,b in put): break
            put.append((X(x),o))
        for a,o in put: d.ellipse([(a-8)*S,(y+o-8)*S,(a+8)*S,(y+o+8)*S],fill=BLUE,outline="#ffffff",width=S)
        lab=f"{v[0]:.0f} to {v[-1]:.0f} s, median {st.median(v):.0f} s"; b=d.textbbox(((X(v[-1])+20)*S,y*S),lab,font=f(16),anchor="lm"); d.rectangle([b[0]-4*S,b[1]-3*S,b[2]+4*S,b[3]+3*S],fill="#ffffff")
        t(X(v[-1])+20,y,f"{v[0]:.0f} to {v[-1]:.0f} s, median {st.median(v):.0f} s",f(16),INK,"lm")
rt=[float(r["rto_s"]) for r in R]; ab=[r for r in R if r["condition"]=="abrupt"]; gp=[float(r["rpo_s"]) for r in ab]
top=lambda v,s:int((max(v)*1.45)//s+1)*s
panel(40,"Restore time: from kubectl apply to the first committed write",f"One dot is one restore, {len(R)} in all. Dots with nearly the same time are stacked.",key="rto_s",rows=R,hi=top(rt,20),step=20)
panel(382,"Seconds of writes lost after an abrupt failure",f"One dot is one restore, {len(ab)} in all. With the last WAL segment archived, no commit was lost.",key="rpo_s",rows=ab,hi=top(gp,60),step=60)
t(48,716,"CloudNativePG 1.30.1, PostgreSQL 18.7, k3s v1.37.2, one node in a cloud sandbox VM, object store on the same node",f(14),SEC)
t(1152,714,"MOKS-Labs",f(18,"SemiBold"),"#8a8a8a","ra")
im.save(sys.argv[2],optimize=True); print(im.size)
