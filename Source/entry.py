from single import knots
from array import array
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

def redraw_entry(t):
    if not t['post'].italicAngle:return
    gly=t['glyf']
    for name,end in [('v',20),('y',32)]:
        masters,vs=knots(t,name)
        glyph=gly[name]
        assert list(glyph.endPtsOfContours)==[end+2]
        for (w,op),pts in masters.items():
            def extend(i,j,y):
                a,b=pts[i];c,d=pts[j]
                return round(a+(c-a)*(y-b)/(d-b))
            # Straight main stroke, a single sloped entry and a flat crown.
            apex=extend(6,7,3113)
            knee_y=2450-19*w
            knee=extend(end,end-1,knee_y)
            nose=knee-round(423-26*w-12*op-[0,0,18,74,48,0][w]*(.36+.64*op))
            depth=170+28*w-12*op
            lower=knee_y+175-12*w
            entry=[(nose,lower+depth),(apex-(148+42*w),3113),(apex,3113)]
            masters[w,op]=entry+pts[7:end]+[(knee,knee_y),(nose,lower)]+pts[-4:]
        glyph.flags=array('B',[1,1,1]+list(glyph.flags[7:end])+[1,1])
        glyph.endPtsOfContours=[len(glyph.flags)-1]
        base=masters[0,0]
        glyph.coordinates=GlyphCoordinates(base[:-4])
        gly._setCoordinates(name,base[:],t['hmtx'].metrics)
        for (w,op),v in vs.items():
            if w and op:
                v.coordinates=[(x-a-b+c,y-d-e+f) for (x,y),(a,d),(b,e),(c,f) in zip(masters[w,op],masters[w,0],masters[0,op],base)]
            else:v.coordinates=[(x-a,y-b) for (x,y),(a,b) in zip(masters[w,op],base)]

