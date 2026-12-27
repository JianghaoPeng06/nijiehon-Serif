from fontTools.ttLib import TTFont
import uharfbuzz as hb
from pathlib import Path
import io
d=Path(__file__).resolve().parent.parent
paths=list(d.rglob('*.ttf'))+list(d.glob('*.woff2'))
assert len(paths)==8
def shape(s,**kw):
 b=hb.Buffer();b.add_str(s);b.guess_segment_properties();hb.shape(h,b,kw)
 return [(f.getGlyphName(i.codepoint),p.x_advance,p.x_offset,p.y_offset) for i,p in zip(b.glyph_infos,b.glyph_positions)]
for p in paths:
 f=TTFont(p);buf=io.BytesIO();f.flavor=None;f.save(buf);h=hb.Font(hb.Face(buf.getvalue()));c=set(f.getBestCmap())
 assert f['name'].getDebugName(5)=='Version 0.402'
 italic='Italic' in p.name
 for glyph in ['g','g.sup','g.den','g.sub']:
  assert f['glyf'][glyph].numberOfContours==(2 if italic else 3),(p,glyph)
 for char in 'ğġĝģǧ':
  g=f['glyf'][f.getBestCmap()[ord(char)]]
  assert g.isComposite() and g.components[0].glyphName=='g'
 if italic:
  for name in ('m','n','h','i','l','u','d','a','v','w','y','r','p','q','t','k','x'):
   assert f['glyf'][name].numberOfContours>0
  # Compare the final 12-point hook relative to its stem in the actual files.
  def hook(k,i):
   ps=f['glyf'][k].coordinates
   return [(x-ps[i][0],y) for x,y in ps[i:i+12]]
  ref=hook('l',8)
  for k,i in [('i',8),('n',31),('h',31),('m',38),('u',16)]:
   curve=hook(k,i)
   # Lower arc spans each actual stem width. Compare the shared tangent handles.
   dw=curve[-1][0]-ref[-1][0]
   for j,((x,y),(u,v)) in enumerate(zip(curve,ref)):
    factor=([0]*8+[.17,.64,1,1])[j]
    assert abs(x-u-factor*dw)<=3 and y==v,(p,k,j)
 for w in [300,400,550,700,800]:
  for o in [16,32,48]:
   h.set_variations({'wght':w,'opsz':o})
   for date in ['2026/12/27','1/2/3','27/12/2026','12/12/12/12']:
    assert shape(date,frac=True)==shape(date),date
   assert shape('13/16',frac=True)[2][0]=='fraction'
   for left in 'EL':
    for flat in [False,True]:
     assert len({shape(left+x,ss02=flat)[0][1] for x in 'eêëēĕėě'})==1,(p,w,o,left,flat)
   for count in range(3,13):
    assert [x[0] for x in shape('f'*count)]==['f.join']*(count-2)+['f_f']
   assert shape('e')[0][0]=='e' and shape('e',ss02=True)[0][0]=='e.flat'
   assert shape('3')==shape('3',onum=True)!=shape('3',lnum=True)
   assert len(set(x[1] for x in shape('0123456789',tnum=True)))==1
   from unicodedata import normalize
   target=1170-round((o-16)*120/32) if 'fvar' in f else 1050
   if italic and 'fvar' in f:target-=round((w-300)*.18*(48-o)/32)
   assert [a[1] for a in shape(' \u00a0')]==[target,target]
   for i,letter in enumerate('EOeo'):
    below=normalize('NFC',letter+'\u0323')
    for j,mark in enumerate('\u0301\u0300\u0304'):
     above=normalize('NFC',letter+mark)
     for seq in [below+'+'+above,above+'+'+below,below+'+'+mark,above+'+\u0323']:
      assert len(shape(seq))>1
      assert [g[0] for g in shape(seq,ss03=True)]==[f.getBestCmap()[0xe001+3*i+j]],(seq,p)
   if 'fvar' in f:
    assert shape('ffffff')[0][1]=={300:1893,400:1893,550:1917,700:1965,800:2001}[w]

   for i,n in enumerate(f.getGlyphOrder()):
    r=h.get_glyph_extents(i)
    if r and (r.y_bearing>5860 or r.y_bearing+r.height< -1660):
     raise AssertionError((p,w,o,n,r))
 print(p.name,'OK')







