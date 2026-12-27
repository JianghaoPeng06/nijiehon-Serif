from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent.parent)
Path('Office').mkdir(exist_ok=True)
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
for it,sty in enumerate(['Roman','Italic']):
 t=TTFont(recalcTimestamp=False)
 t.importXML('Source/'+sty+'.ttx')
 from upgrade import upgrade
 upgrade(t)
 from design import refine
 refine(t)
 from widths import apply_widths
 apply_widths(t)
 from entry import redraw_entry
 redraw_entry(t)
 from family import redraw
 redraw(t)
 from capitals import capitals
 capitals(t)
 t.save('nijiehon-Serif-'+sty+'.ttf')
 t.flavor='woff2'
 t.save('nijiehon-Serif-'+sty+'.woff2')
 t.flavor=None
 for bold,w in enumerate([400,700]):
  f=instantiateVariableFont(t,{'wght':w,'opsz':48})
  style=['Regular','Italic','Bold','Bold Italic'][2*bold+it]
  family='nijiehon Serif Office'
  ps=family.replace(' ','')+'-'+style.replace(' ','')
  if 'STAT' in f:del f['STAT']
  f['name'].names=[n for n in f['name'].names if n.nameID!=25 and n.nameID<256]
  for n in f['name'].names:
   v={1:family,2:style,3:'0.402;NIJI;'+ps,4:family+' '+style,6:ps,16:family,17:style}.get(n.nameID)
   if v:n.string=v.encode(n.getEncoding())
  f['OS/2'].fsSelection=128+it+32*bold+64*(not (it or bold))
  f['head'].macStyle=bold+it*2
  f.save('Office/'+ps+'.ttf')






