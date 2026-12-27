from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib.builder import buildLigatureSubstSubtable,buildLookup
from unicodedata import normalize
from optical_space import apply_spacing

def accents(t):
    cmap=t.getBestCmap()
    rules={}
    for i,letter in enumerate('EOeo'):
        below=normalize('NFC',letter+'\u0323')
        for j,mark in enumerate('\u0301\u0300\u0304'):
            above=normalize('NFC',letter+mark)
            for seq in [below+'+'+above,above+'+'+below,below+'+'+mark,above+'+\u0323']:
                rules[tuple(cmap[ord(c)] for c in seq)]=cmap[0xe001+3*i+j]
    table=t['GSUB'].table
    ll=table.LookupList
    ll.Lookup.append(buildLookup([buildLigatureSubstSubtable(rules)]))
    ll.LookupCount=len(ll.Lookup)
    rec=ot.FeatureRecord();rec.FeatureTag='ss03';rec.Feature=ot.Feature()
    rec.Feature.FeatureParams=None;rec.Feature.LookupListIndex=[ll.LookupCount-1];rec.Feature.LookupCount=1
    fl=table.FeatureList
    idx=next(i for i,r in enumerate(fl.FeatureRecord) if r.FeatureTag>'ss03')
    fl.FeatureRecord.insert(idx,rec);fl.FeatureCount+=1
    for sr in table.ScriptList.ScriptRecord:
        for lang in [sr.Script.DefaultLangSys]+[x.LangSys for x in sr.Script.LangSysRecord]:
            if lang is None:continue
            lang.FeatureIndex=sorted([i+(i>=idx) for i in lang.FeatureIndex]+[idx])
            lang.FeatureCount=len(lang.FeatureIndex)
            if idx<=lang.ReqFeatureIndex<65535:lang.ReqFeatureIndex+=1

def refine(t):
    composite_min={k:t['glyf'][k].xMin for k in t.getGlyphOrder() if t['glyf'][k].isComposite()}
    apply_spacing(t)
    accents(t)
    breathing_room(t)
    italic=t['post'].italicAngle!=0
    slope=0.176327 if italic else 0
    for k in t.getGlyphOrder():
        gl=t['glyf'][k]
        if gl.numberOfContours<=0:continue
        feet=[]
        ff=k.startswith('f_f') or k=='f.join'
        if italic and (k in set('ilnmhrkf')|{'dotlessi','uniE00F','ij','lslash','ldot','napostrophe','longs','f.join'} or k.startswith('f_')):
            flags=[v&1 for v in gl.flags]
            for i in range(len(flags)-11):
                if flags[i:i+12]==[1,0,0,0,1,1,1,1,0,0,0,1] and abs(gl.coordinates[i+5][1])<40 and gl.coordinates[i+5][0]-gl.coordinates[i+6][0]>900:
                    feet.append(i)
        if not (feet or ff or k in ('g','o','e','e.flat','uniE007','uniE008','uniE009') or italic and k in ('v','w','y','u')):continue
        vs=t['gvar'].variations[k]
        assert len(vs)==11,k
        raw,ctrl=t['glyf']._getCoordinatesAndControls(k,t['hmtx'].metrics)
        deltas={}
        for v in vs:
            v.calcInferredDeltas(raw,ctrl.endPts)
            key=(round(v.axes.get('wght',(0,0,0))[1]*5),int('opsz' in v.axes))
            deltas[key]=v
        masters={}
        for w in range(6):
            for op in range(2):
                pts=list(raw)
                for key in {(w,op),(w,0),(0,op)}-{(0,0)}:
                    pts=[(x+u,y+v) for (x,y),(u,v) in zip(pts,deltas[key].coordinates)]
                def move(j,dx=0,dy=0):
                    x,y=pts[j];pts[j]=(round(x+dx+slope*dy),round(y+dy))
                def ux(j):return pts[j][0]-slope*pts[j][1]
                for i in feet:
                    R,L=ux(i),ux(i+11)
                    b=pts[i+5][1];H=pts[i][1]-b
                    # Keep a short upturned exit on the final stem only.
                    tail=i==max(feet,key=lambda pt:gl.coordinates[pt][0]) and k not in ('f','r','f.join','f_f','f_j','f_b','f_thorn','f_f_j','f_f_b','f_f_thorn','k','f_k','f_f_k')
                    if tail:
                        ext=392-18*w-12*op
                        rise=.61+.026*w+(.05 if k in ('l','lslash','ldot','f_l','f_f_l') else 0)
                        curve=[(R,.76),(R+ext*.08,rise-.12),(R+ext*.48,rise-.12),(R+ext,rise),
                               (R+ext*1.09,rise-.34-.018*w),(R+ext*.47,-.095),
                               (L+(R-L)*.79,-.095),(L+(R-L)*.36,-.095),(L,.27),(L,.68)]
                        gl.flags[i+6]=0
                    else:
                        curve=[(R,.82),(R,.66),(R,.45),(R,.25),(R,0),(L,0),(L,.25),(L,.45),(L,.66),(L,.82)]
                    for j,(x,y) in enumerate(curve,i+1):
                        y=round(b+y*H)
                        px,py=pts[j]
                        keep=.10*(1-op) if not tail else 0
                        pts[j]=(round((x+slope*y)*(1-keep)+px*keep),round(y*(1-keep)+py*keep))
                if ff:
                    extra=[0,0,12,36,72,108][w]
                    for j in range(len(pts)-4):
                        move(j,extra*max(0,min(1,(ux(j)-1480)/970)))
                    move(-3,extra)
                if italic and k in ('v','w','y'):
                    for j in range(len(pts)-4):
                        if pts[j][1]>2750:
                            move(j, (110 if j in (0,len(pts)-5) else -110 if j in (1,2) else 0)*min(1,(pts[j][1]-2750)/200))
                if italic and k=='u':
                    for j in (10,11):move(j,245)
                if k=='g':
                    for j in (7,8,9):move(j,-100 if italic else -35*op)
                    for j in range(42,54):move(j,0,(pts[j][1]+380)*(.045*op+.035*italic))
                if op and k=='o':
                    for j in range(18,38):move(j,0,(pts[j][1]-1525)*.022)
                if op and k in ('e','e.flat','uniE007','uniE008','uniE009'):
                    for j in range(25,35):move(j,0,(pts[j][1]-2130)*.034)
                if italic:
                    def setpt(i,x,y):
                        pts[i]=(round(x+slope*y),round(y))
                    if k in ('n','h','m','f_h','f_f_h'):
                        # Let the arch grow out of the stem well below the cap of the shoulder.
                        if k=='m':
                            j=30
                            apex=ux(26)+82
                            join=ux(55)-36
                            setpt(24,ux(8),1890+49*w)
                            setpt(8,ux(8),1890+49*w)
                            setpt(25,ux(8)+178,3113)
                            setpt(26,apex,3113)
                            setpt(27,apex+.54*(join-apex),3113)
                            setpt(28,join-49,2750)
                            gl.flags[28]=0
                            setpt(29,join,2360)
                            setpt(30,join,1870+43*w)
                            setpt(52,ux(55),1280+40*w)
                            setpt(53,ux(55),1130)
                            setpt(54,ux(55),945)
                            setpt(67,ux(67),pts[67][1]-60)
                            setpt(68,ux(67),pts[68][1]+55)
                            setpt(69,ux(69)+54,pts[69][1]+55)
                            setpt(70,ux(9)+170,pts[70][1]+55)
                            setpt(71,ux(9),1300+36*w)
                            setpt(9,ux(9),1300+36*w)
                            setpt(72,ux(9)-58,1580+38*w)
                        else:
                            j={'n':24,'h':24,'f_h':14,'f_f_h':22}[k]
                            setpt(j,ux(j),1840+42*w)
                            if j==24:
                                setpt(8,ux(24),pts[24][1])
                                setpt(9,ux(46),1250+30*w)
                                setpt(47,ux(46)-72,1540+35*w)
                            setpt(j+22,ux(j+22),1250+30*w)
                        top=3113
                        setpt(j+1,ux(j)+215,top)
                        setpt(j+2,ux(j+2)+90,top)
                        setpt(j+3,ux(j+2)+.49*(ux(j+6)-ux(j+2)),top)
                        setpt(j+4,ux(j+6),pts[j+4][1]-4)
                        setpt(j+5,ux(j+6),pts[j+5][1]+18)
                        setpt(j+18,ux(j+17),pts[j+18][1]-56)
                        hy=pts[j+20][1]+53
                        setpt(j+19,ux(j+17),hy)
                        setpt(j+20,ux(j+20)+15,hy)
                        setpt(j+21,ux(j+22)+170,hy)
                    if k=='v':
                        # A cut entry and a tapered, rounded upstroke.
                        a,b,c,d=map(ux,[20,6,8,17])
                        
                        points=[(a-245,2800),(b-128,3113),(b+8,3113),
                                (b-54,2900),(b-46,2760),(b-32,2660),(b,pts[6][1]),
                                (ux(7)-30,pts[7][1]-30),
                                (c-46,2400),(c+13,2587),(c-95,2710),
                                (c-180,2807),(c-255,2875),(c-268,3051),
                                (d+188,3051),(d+198,2848),(d+122,2680),(d,2480),
                                (ux(18)-20,-32),(ux(19)-20,-32),
                                (a,pts[20][1]),(a-55,2680),(a-247,2670)]
                        for j,(x,y) in enumerate(points):setpt(j,x,y)
                        


                masters[w,op]=pts
        t['glyf']._setCoordinates(k,masters[0,0][:],t['hmtx'].metrics)
        for (w,op),v in deltas.items():
            base=masters[0,0]
            if w and op:
                v.coordinates=[(x-a-b+c,y-d-e+f) for (x,y),(a,d),(b,e),(c,f) in zip(masters[w,op],masters[w,0],masters[0,op],base)]
            else:v.coordinates=[(x-a,y-b) for (x,y),(a,b) in zip(masters[w,op],base)]




    # Preserve the original composite origin after changing the base outline.
    if italic:
        from single import single_g
        single_g(t)
    for k,old in composite_min.items():
        g=t['glyf'][k]
        g.recalcBounds(t['glyf'])
        advance,lsb=t['hmtx'][k]
        t['hmtx'][k]=(advance,lsb+g.xMin-old)

def breathing_room(t):
    from fontTools.otlLib.builder import buildPairPosGlyphsSubtable,buildValue
    pairs={}
    for lefts,rights,dx in [
        (['W','V','Y'],['ibreve','itilde'],72),
        (['f','f_f'],['parenright','bracketright'],54),
        (['T'],['udieresis'],36),
        (['E'],['odieresis'],54)]:
        for left in lefts:
            for right in rights:
                pairs[left,right]=(buildValue({'XAdvance':dx}),None)
    tbl=t['GPOS'].table
    ll=tbl.LookupList
    ll.Lookup.append(buildLookup([buildPairPosGlyphsSubtable(pairs,t.getReverseGlyphMap())]))
    ll.LookupCount=len(ll.Lookup)
    for r in tbl.FeatureList.FeatureRecord:
        if r.FeatureTag=='kern':
            r.Feature.LookupListIndex.append(ll.LookupCount-1)
            r.Feature.LookupCount=len(r.Feature.LookupListIndex)




