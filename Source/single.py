from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from array import array
S=.176327

def knots(t,k):
    raw,ctrl=t['glyf']._getCoordinatesAndControls(k,t['hmtx'].metrics)
    deltas={}
    for v in t['gvar'].variations[k]:
        v.calcInferredDeltas(raw,ctrl.endPts)
        key=(round(v.axes.get('wght',(0,0,0))[1]*5),int('opsz' in v.axes))
        deltas[key]=v
    assert len(deltas)==11
    out={}
    for w in range(6):
        for op in range(2):
            pts=list(raw)
            for key in {(w,op),(w,0),(0,op)}-{(0,0)}:
                pts=[(x+u,y+v) for (x,y),(u,v) in zip(pts,deltas[key].coordinates)]
            out[w,op]=pts
    return out,deltas

def single_g(t):
    bowls,_=knots(t,'a')
    flags=t['glyf']['a'].flags
    for k in ['g','g.sup','g.sub','g.den']:
        masters,vs=knots(t,k)
        for (w,op),old in masters.items():
            a=bowls[w,op]
            def x(i):return a[i][0]-S*a[i][1]
            R=x(2);L=x(10)
            tip=x(17)+48
            floor=-1190
            inner=floor+268+48*w-22*op
            end= -620+31*w
            # Two tangent arcs turn the stem into a left-facing open descender.
            turn=[(R,75,1),(R,-590,0),(R-650,floor,0),(1460,floor,1),
                  (820,floor,0),(tip+90,-972,0),(tip,end-80,1),
                  (tip+195+47*w,end+18,1),(tip+420,inner,0),(1330,inner,1),
                  (L,inner,0),(L,24,1)]
            points=a[:3]+[(u+S*y,y) for u,y,_ in turn]+a[10:-4]
            if k!='g':
                lo=min(y for x0,y in old[:-4]);hi=max(y for x0,y in old[:-4])
                sy=(hi-lo)/(3113-floor)
                sx=(old[-3][0]-old[-4][0])/(a[-3][0]-a[-4][0])
                points=[((u-S*y)*sx+S*(lo+(y-floor)*sy),lo+(y-floor)*sy) for u,y in points]
            masters[w,op]=[(round(u),round(y)) for u,y in points]+old[-4:]
        glyph=t['glyf'][k]
        glyph.flags=array('B',list(flags[:3])+[p[2] for p in turn]+list(flags[10:]))
        glyph.numberOfContours=2
        glyph.endPtsOfContours=[24+len(turn)-7,38+len(turn)-7]
        base=masters[0,0]
        glyph.coordinates=GlyphCoordinates(base[:-4])
        t['glyf']._setCoordinates(k,base[:],t['hmtx'].metrics)
        for (w,op),v in vs.items():
            if w and op:
                v.coordinates=[(x-a-b+c,y-d-e+f) for (x,y),(a,d),(b,e),(c,f) in zip(masters[w,op],masters[w,0],masters[0,op],base)]
            else:v.coordinates=[(x-a,y-b) for (x,y),(a,b) in zip(masters[w,op],base)]

