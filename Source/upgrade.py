from pathlib import Path
from copy import deepcopy
from fontTools.otlLib.builder import buildPairPosGlyphsSubtable

def upgrade(t):
    assert t['name'].getDebugName(5)=='Version 0.401'
    for n in t['name'].names:
        if n.nameID in (3,5):
            n.string=n.toUnicode().replace('0.401','0.402').encode(n.getEncoding())
    t['head'].fontRevision=0.402
    a=t['OS/2']; h=t['hhea']
    a.usWinAscent=a.sTypoAscender=h.ascent=5860
    a.usWinDescent=1660
    a.sTypoDescender=h.descent=-1660
    a.sTypoLineGap=h.lineGap=0
    # Ignore both slashes around 1-8 intervening digits.
    l=t['GSUB'].table.LookupList.Lookup[28]
    rule,=l.SubTable
    digit=rule.BacktrackCoverage[0]; slash=rule.InputCoverage[0]
    assert slash.glyphs==['slash']
    guards=[]
    for size in range(1,9):
        for side in ('Backtrack','LookAhead'):
            g=deepcopy(rule)
            g.SubstLookupRecord=[]; g.SubstCount=0
            setattr(g,side+'Coverage',[digit]*size+[slash])
            setattr(g,side+'GlyphCount',size+1)
            guards.append(g)
    l.SubTable=guards+[rule];l.SubTableCount=len(l.SubTable)
    # Only E/L borrow the variable adjustment. Keep T/V/W accent exceptions.
    lookup=t['GPOS'].table.LookupList.Lookup[2]
    s,=lookup.SubTable
    pairs={}
    for left in 'EL':
        row=s.Class1Record[s.ClassDef1.classDefs.get(left,0)]
        for accent in 'êëēĕėě':
            for suffix in ('','.flat'):
                right=t.getBestCmap()[ord(accent)]+suffix
                value=row.Class2Record[s.ClassDef2.classDefs['e'+suffix]].Value1
                pairs[left,right]=(deepcopy(value),None)
    lookup.SubTable.insert(0,buildPairPosGlyphsSubtable(pairs,t.getReverseGlyphMap()))
    lookup.SubTableCount=2
