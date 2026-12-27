from single import knots,S
from string import ascii_uppercase

def capitals(t):
    if not t['post'].italicAngle:return
    gly=t['glyf']
    metrics=t['hmtx'].metrics
    for k in ascii_uppercase:
        g=gly[k]
        src,vs=knots(t,k)
        masters={}
        # Detect equivalent brackets in either winding, including reflected corners.
        spans=[]
        start=0
        for end in g.endPtsOfContours:
            for i in range(start,end+1):
                for step in (-1,1):
                    ids=[start+(i-start+j*step)%(end-start+1) for j in range(6)]
                    if [g.flags[j]&1 for j in ids]!=[1,1,0,0,0,1]:continue
                    (x,y),(a,b),*_,(c,d)=[src[0,0][j] for j in ids]
                    if y in (0,4068) and abs(a-x-S*(b-y))<4 and 430<abs(d-y)<700:
                        spans.append(ids)
            start=end+1
        for (w,op),pts in src.items():
            prev=src[max(0,w-1),op]
            alpha=[0,.08,.13,.20,.29,.23][w]
            dx=(pts[-3][0]-prev[-3][0])*alpha/2
            if k in 'OQCG':dx=0
            out=[(x+(a-x)*alpha+dx,y+(b-y)*alpha) for (x,y),(a,b) in zip(pts[:-4],prev)]
            for ids in spans:
                for j,p in zip(ids,bracket([out[i] for i in ids])):out[j]=p
            masters[w,op]=[(round(x),round(y)) for x,y in out]+pts[-4:]
        base=masters[0,0]
        gly._setCoordinates(k,base[:],metrics)
        for (w,op),v in vs.items():
            if w and op:
                v.coordinates=[(x-a-b+c,y-d-e+f) for (x,y),(a,d),(b,e),(c,f) in zip(masters[w,op],masters[w,0],masters[0,op],base)]
            else:v.coordinates=[(x-a,y-b) for (x,y),(a,b) in zip(masters[w,op],base)]
        print(k,len(spans))


def bracket(points):
    # Scale the bracket reach in unslanted space, smooth the transition to the stem.
    x,y=points[0]
    u,v=points[-1]
    reach=(u-x)-S*(v-y)
    result=[]
    for (a,b),shift,rise in zip(points,[.115,.115,.078,.031,0,0],[0,.09,.078,.047,0,0]):
        dy=(y-b)*rise
        result.append((a+shift*reach+S*dy,b+dy))
    return result
