"""Italic spacing pass. Move stems and joins, never rescale outlines."""
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.otlLib.builder import buildPairPosGlyphsSubtable,buildLookup,buildValue
from fontTools.varLib.builder import buildVarData,buildVarDevTable,buildVarRegion
import unicodedata

def amounts(k):
    if k in ('h','n','f_h','f_f_h'):return [156,138,150,156,168,165]
    if k=='m':return [300,260,276,300,330,354]
    if k=='u':return [132,118,122,132,138,144]
    if k=='v':return [148,144,196,244,288,318]
    if k=='w':return [200,192,246,300,336,372]
    if k=='o':return [126,135,138,144,156,156]
    if k=='e':return [60,60,66,78,90,114]
    if k in ('b','p','q','d'):return [102,96,102,114,126,132]
    if k in ('i','l'):return [84,90,108,132,156,162]
    return [0]*6

def weight_map(k,n):
    shifts=[0.] * n
    def block(start,end,amount):
        for i in range(start,end+1):shifts[i]=amount
    if k in ('n','h','f_h','f_f_h'):
        j={'n':24,'h':24,'f_h':14,'f_f_h':22}[k]
        # Preserve both stems, their feet and tangent directions.
        block(j+3,j+19,1)
        shifts[j+2]=.66;shifts[j+20]=.69
    if k=='m':
        block(27,31,.5);block(33,49,1);block(51,68,.5)
        shifts[26]=.33;shifts[32]=.82;shifts[50]=.83;shifts[69]=.34
    if k=='u':
        block(7,23,1);shifts[6]=shifts[24]=.48
    if k=='v':
        block(8,17,1);shifts[7]=shifts[18]=shifts[19]=.5
    if k=='w':
        block(7,7,.25);block(8,18,.5);shifts[19]=.75;block(20,29,1)
        block(30,31,.75);shifts[32]=.50;block(33,34,.25)
    if k in ('i','l','dotlessi'):
        # Trim the exit and sidebearing, preserve stem width and dot.
        shifts[10]=.08;shifts[11]=.21;shifts[12]=shifts[13]=.37;shifts[14]=.19
    if k in ('e','e.flat','eogonek','eogonek.flat','uniE007','uniE008','uniE009'):
        block(0,1,.4);block(8,10,.5);block(11,13,1)
        block(17,18,.43);block(19,23,1);shifts[24]=.6
        off=15 if k.startswith('eogonek') else 0
        if off:block(24,39,.62)
        block(26+off,28+off,1);block(29+off,31+off,.5)
        if n>35+off:block(35+off,n-1,.5)
    if k in ('o','uni01EB','uniE00A','uniE00B','uniE00C'):
        off=15 if k=='uni01EB' else 0
        block(0,1,.55);block(2,7,1);block(8,10+off,.5);shifts[17+off]=.4
        block(18+off,19+off,.44);block(27+off,29+off,.53);block(30+off,36+off,1);shifts[37+off]=.6
        if n>38+off:block(38+off,n-1,.5)
    if k in ('b','p'):
        block(9,11,.48);block(12,18,1);block(19,21,.5)
        q=9 if k=='p' else 0
        block(30+q,32+q,.5);block(33+q,38+q,1);block(39+q,41+q,.48)
    if k in ('d','q'):
        q=-6 if k=='q' else 0
        block(0,12+q,1);block(13+q,15+q,.5);block(23+q,25+q,.5);block(26+q,27+q+(8 if q else 0),1)
        j=2 if q else 0
        block(28+j,29+j,1);block(30+j,32+j,.5);block(39+j,41+j,.5)
    if k=='uogonek':
        block(7,35,1);shifts[6]=shifts[36]=.5
    return shifts

def apply_widths(t):
    if not t['post'].italicAngle:return
    gly=t['glyf'];mt=t['hmtx'].metrics;gv=t['gvar'].variations
    regions=sorted([v.axes for v in gv['n'] if set(v.axes)=={'wght'}],key=lambda a:a['wght'][1])
    assert len(regions)==5
    aliases={'f_l':'l','f_f_l':'l','f_i':'i','f_f_i':'i','dotlessi':'i','uniE00F':'i','iogonek':'i','uogonek':'u','lslash':'l','ldot':'l','uni01EB':'o'}
    aliases.update(dict.fromkeys(['e.flat','eogonek','eogonek.flat','uniE007','uniE008','uniE009'],'e'))
    aliases.update(dict.fromkeys(['uniE00A','uniE00B','uniE00C'],'o'))
    for k in t.getGlyphOrder():
        g=gly[k]
        base=g.components[0].glyphName if g.isComposite() else k
        values=amounts(aliases.get(base,base))
        if not values[0]:continue
        coords,ctrl=gly._getCoordinatesAndControls(k,mt)
        for v in gv[k]:v.calcInferredDeltas(coords,ctrl.endPts)
        if g.isComposite():
            ratios=[0]+[.5]*(len(g.components)-1)
        else:ratios=weight_map(k,len(coords)-4)
        ratios+= [0,1,0,0]
        delta=lambda a:[(-round(a*r),0) for r in ratios]
        def update(pts,diffs):return [(x+dx,y) for (x,y),(dx,_) in zip(pts,diffs)]
        default=delta(values[0])
        gly._setCoordinates(k,update(coords,default),mt)
        for region,amount in zip(regions,values[1:]):
            diff=[(x-u,0) for (x,_),(u,_) in zip(delta(amount),default)]
            var=next((v for v in gv[k] if v.axes==region),None)
            if var is None:gv[k].append(TupleVariation(region,diff))
            else:var.coordinates=update(var.coordinates,diff)
    for k in ('space','uni00A0'):
        for region,a in zip(regions,[18,36,54,72,90]):
            for axes,dx in [(region,-a),({**region,'opsz':(0,1,1)},a)]:
                gv[k].append(TupleVariation(axes,[(0,0),(dx,0),(0,0),(0,0)]))
    smooth_hooks(t)
    add_spacing(t,regions)

def add_spacing(t,regions):
    from fontTools.otlLib.builder import buildPairPosClassesSubtable
    from pathlib import Path
    import json
    samples=json.loads(Path(__file__).with_name('pairs.json').read_text())
    # 6 weight knots x 2 optical sizes; mixed terms preserve both endpoints.
    store=t['GDEF'].table.VarStore
    ops={'opsz':(0,1,1)}
    supports=[ops]+regions+[{**r,**ops} for r in regions]
    axis=[a.axisTag for a in t['fvar'].axes]
    rl=store.VarRegionList
    indices=[]
    for support in supports:
        indices.append(len(rl.Region))
        rl.Region.append(buildVarRegion(support,axis))
    rl.RegionCount=len(rl.Region)
    classes={l:{l} for l in 'abcdefghijklmnopqrstuvwxyz'}
    for cp,k in t.getBestCmap().items():
        root=unicodedata.normalize('NFD',chr(cp))[0]
        if root in classes and root!='i':
            classes[root].add(k)
            if k+'.flat' in t['glyf']:classes[root].add(k+'.flat')
    keys={k:tuple(sorted(v)) for k,v in classes.items()}
    rows={};pairs={}
    for (l,r),v in samples.items():
        assert len(v)==12
        deltas=[v[1]-v[0]]+[a-v[0] for a in v[2::2]]+[b-a-v[1]+v[0] for a,b in zip(v[2::2],v[3::2])]
        idx=rows.setdefault(tuple(deltas),len(rows))
        dev=buildVarDevTable(len(store.VarData)*65536+idx)
        pairs[keys[l],keys[r]]=(buildValue({'XAdvance':v[0],'XAdvDevice':dev}),None)
    store.VarData.append(buildVarData(indices,list(rows)))
    store.VarDataCount=len(store.VarData)
    gp=t['GPOS'].table
    sub=buildPairPosClassesSubtable(pairs,t.getReverseGlyphMap())
    ll=gp.LookupList
    ll.Lookup.append(buildLookup([sub]))
    ll.LookupCount=len(ll.Lookup)
    for r in gp.FeatureList.FeatureRecord:
        if r.FeatureTag=='kern':
            r.Feature.LookupListIndex.append(ll.LookupCount-1)
            r.Feature.LookupCount=len(r.Feature.LookupListIndex)

def smooth_hooks(t):
    # Keep the inner turn of the ogonek moving forwards in the heaviest masters.
    from single import knots
    for k,i in [('eogonek',29),('eogonek.flat',29),('uni01EB',13),('uogonek',24),('iogonek',14)]:
        masters,vs=knots(t,k)
        for (w,op),pts in masters.items():
            start=pts[i-1][0]
            if pts[i][0]-start<55:
                x,y=pts[i]
                pts[i]=(start+55,y)
                pts[i+1]=(max(start+116,pts[i+1][0]),y)
        base=masters[0,0]
        t['glyf']._setCoordinates(k,base[:],t['hmtx'].metrics)
        for (w,op),v in vs.items():
            if w and op:
                v.coordinates=[(x-a-b+c,y-d-e+f) for (x,y),(a,d),(b,e),(c,f) in zip(masters[w,op],masters[w,0],masters[0,op],base)]
            else:v.coordinates=[(x-a,y-b) for (x,y),(a,b) in zip(masters[w,op],base)]

