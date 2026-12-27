"""One arch, rotated for u, and one tangent exit for italic downstrokes."""
from single import knots,S
from array import array
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

def arch(A,B,C,w,op,flip=False):
    # A: preceding stem edge, B/C: inner/outer edge of following stem.
    sign=-1 if flip else 1
    span=(C-A)*sign
    gap=(B-A)*sign
    def p(dx,y,on=1):
        return (A+sign*dx,3051-y if flip else y,on)
    crest=3113
    inner=crest-365-45*w+op*23
    peak=gap*.61+(span-gap)*.355
    peak2=gap*.67
    # Balance the two shoulders with a horizontal tangent at the crown.
    start=1740+65*w
    drop=crest-start
    left=peak*.345
    right=(span-peak)*.38
    fall=455
    outer=[p(0,start),p(peak*.25,crest-drop*.465,0),p(peak-left,crest,0),p(peak,crest),
           p(peak+right,crest,0),p(span,crest-fall,0),p(span,2100)]
    inside=[p(gap,1930),p(gap,inner-310,0),p(peak2+(gap-peak2)*.38,inner,0),p(peak2,inner),
            p(peak2*.61,inner,0),p(0,1430-15*w,0),p(0,810+38*w)]
    return outer,inside

def exit_curve(L,R,w,op):
    # The turns begin before the baseline, with a horizontal tangent at the low point.
    W=R-L
    ext=367-24*w-44*op
    y=295+30*w-13*op
    bottom=-60
    low=L+W*.83
    return [(R,765+32*w,1),(R,y+145,0),(R+.22*ext,y,0),
            (R+.55*ext,y,1),(R+.80*ext,y,0),(R+ext,y+55,1),
            (R+ext*1.12,y-115-20*w,1),(R+.47*ext,bottom,0),
            (low,bottom,1),(L+.36*W,bottom,0),(L,305+33*w,0),(L,765+32*w,1)]

def redraw(t):
    if not t['post'].italicAngle:return
    gly=t['glyf'];metrics=t['hmtx'].metrics
    archStart={'n':24,'h':24,'f_h':14,'f_f_h':22,'napostrophe':4}
    feet={'i':8,'l':8,'dotlessi':8,'ldot':4,'lslash':8,'uniE00F':4,'ij':20,
          'f_i':27,'f_l':14,'f_f_l':22,'f_f_i':35}
    for k in [*archStart,*feet,'iogonek','d','a','t','r','p','q','w','k','f_k','f_f_k','x','m','u','uogonek']:
        glyph=gly[k];masters,vs=knots(t,k)
        original=glyph.endPtsOfContours[:]
        for (w,op),pts in masters.items():
            old=[(x-S*y,y,fl&1) for (x,y),fl in zip(pts,glyph.flags)]
            def x(j):return old[j][0]
            def tail(i):return exit_curve(x(i+11),x(i),w,op)
            if k in feet:
                j=feet[k];edits=[(j,j+12,tail(j))]
            elif k in archStart:
                j=archStart[k]
                outer,inner=arch(x(j+22),x(j+17),x(j+6),w,op)
                edits=[(j,j+23,outer+tail(j+6)+inner)]
                if k in ('n','h'):
                    old[8]=outer[0];old[9]=inner[-1]
                    old[47]=(x(46)-65,1280+50*w,1)
            elif k=='iogonek':
                L,R=x(29),x(4)
                hook=exit_curve(L,R,w,op)
                edits=[(4,30,hook[:7]+[(R+.16*(R-L),-23,0)]+old[10:24]+[(L,95,0),(L,710,1)])]
            elif k in ('d','a'):
                start,stop=(4,12) if k=='d' else (3,10)
                L,R=x(stop),x(start)
                end=exit_curve(L,R,w,op)
                end[-2:]=[(L,145,0),(L,337,1)]
                edits=[(start,stop+1,end)]
            elif k=='t':
                L,R=x(19),x(9)
                raw=exit_curve(L,R,w,op)
                span=x(13)-R-63-25*op
                edits=[(9,20,[(R+(u-R)*span/(367-24*w-44*op) if u>R else u,y,b) for u,y,b in raw])]
            elif k=='r':
                outer,inside=arch(x(9),x(9)+1090,x(9)+1690,w,op)
                peak=x(28)
                outer=outer[:3]+[(peak,3113,1)]
                inside=[(x(33),old[33][1],1),(x(9)+213,old[33][1],0),inside[-1]]
                old[8]=outer[0];old[9]=inside[-1]
                edits=[(24,38,outer+old[29:33]+inside+[(x(9)-60,1300+50*w,1)])]
            elif k in ('p','q'):
                R,L=(x(23),x(34)) if k=='p' else (x(24),x(5))
                foot=[(R,-965,1),(L+95+28*w,-1150,1),(L,-1150,1)]
                if k=='p':edits=[(23,35,foot)]
                else:edits=[(0,6,[]),(24,30,foot)]
            elif k=='w':
                # Same asymmetric entry as v/y, narrower to clear the middle arm.
                def intercept(i,j,y):
                    return x(i)+(x(j)-x(i))*(y-old[i][1])/(old[j][1]-old[i][1])
                rise=2450-19*w
                knee=intercept(35,34,rise)
                apex=intercept(6,7,3113)
                toe=knee-355+16*w+14*op
                y0=rise+175-12*w
                edits=[(35,38,[(knee,rise,1),(toe,y0,1)]),
                       (9,19,[(x(9),old[9][1],1),(x(9)-100,2820,1),
                             (intercept(18,19,3113)-130-32*w,3113,1),(intercept(18,19,3113),3113,1)]),
                       (0,7,[(toe,y0+170+28*w-12*op,1),(apex-148-42*w,3113,1),(apex,3113,1)])]
                edits.reverse()
            elif k in ('k','f_k','f_f_k','x'):
                j={'k':36,'f_k':26,'f_f_k':34,'x':19}[k]
                a,b=x(j),x(j+9)
                edits=[(j,j+10,[(a,old[j][1],1),(a+160,235,0),(a+365-21*w,222,1),
                                  (a+390-21*w,35,1),(a+155,-49,0),(a-85,-49,1),
                                  (b+220,-49,0),(b,old[j+9][1],1)])]
                if k=='x':
                    edits.insert(0,(0,7,[(x(0)+30,2780,1),(x(6)-471,3113,1),
                                        (x(6)-330,3113,1),(x(6),old[6][1],1)]))
                    edits.append((42,44,[(x(0)+30,2600,1)]))
            elif k=='m':
                first,inside=arch(x(71),x(66),x(55),w,op)
                second,inside2=arch(x(55),x(47),x(36),w,op)
                old[8]=first[0];old[9]=inside[-1];old[72]=(x(71)-65,1280+50*w,1)
                edits=[(24,55,first+second+tail(36)+inside2),(67,72,inside)]
            else:
                outer,inner=arch(x(8),x(4),x(39 if k=='uogonek' else 27),w,op,True)
                hook=exit_curve(x(8),x(14),w,op)
                if k=='uogonek':
                    # Join the ogonek to the underside of the common terminal.
                    hook=hook[:8]+old[20:34]+[(x(8),800,1)]
                edits=[(4,9,inner),(14,len(old)-1,hook+outer)]
            if k=='napostrophe':edits.append((54,58,[(x(53)+90,old[53][1]+165,0),(x(57)+42,old[57][1],1),(x(57),old[57][1],0)]))
            ends=original[:]
            for a,b,seg in reversed(edits):
                old[a:b]=seg
                ends=[e+len(seg)-(b-a) if e>=b-1 else e for e in ends]
            masters[w,op]=[(round(x0+S*y),round(y)) for x0,y,fl in old]+pts[-4:]
        glyph.flags=array('B',[fl for _,_,fl in old])
        glyph.endPtsOfContours=ends
        base=masters[0,0]
        assert ends[-1]==len(base)-5,k
        glyph.coordinates=GlyphCoordinates(base[:-4])
        gly._setCoordinates(k,base[:],metrics)
        for (w,op),v in vs.items():
            if w and op:
                v.coordinates=[(x-a-b+c,y-d-e+f) for (x,y),(a,d),(b,e),(c,f) in zip(masters[w,op],masters[w,0],masters[0,op],base)]
            else:v.coordinates=[(x-a,y-b) for (x,y),(a,b) in zip(masters[w,op],base)]

