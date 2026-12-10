"""Read cached XLSX values without executing formulas; reject missing numeric caches in mapped metrics."""
import zipfile, xml.etree.ElementTree as ET, posixpath
N={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
def read_book(path):
    with zipfile.ZipFile(path) as z:
        w=ET.fromstring(z.read('xl/workbook.xml')); rel={r.attrib['Id']:r.attrib['Target'] for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        ss=[]
        if 'xl/sharedStrings.xml' in z.namelist(): ss=[''.join(t.text or '' for t in e.iter('{'+N['x']+'}t')) for e in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        out={}
        for s in w.find('x:sheets',N):
            t=rel[s.attrib[R]]; p=t.lstrip('/') if t.startswith('/') else posixpath.normpath(posixpath.join('xl',t)); cells={}
            for c in ET.fromstring(z.read(p)).findall('.//x:sheetData/x:row/x:c',N):
                v=c.find('x:v',N); f=c.find('x:f',N); typ=c.get('t','n'); val=None
                if typ=='inlineStr':val=''.join(e.text or '' for e in c.iter('{'+N['x']+'}t'))
                elif v is not None and v.text is not None:
                    raw=v.text
                    if typ=='s':val=ss[int(raw)]
                    elif typ=='b':val=bool(int(raw))
                    elif typ in ('str','e','d'):val=raw
                    else:val=float(raw)
                cells[c.attrib['r']]={'value':val,'formula':None if f is None else f.text,'type':typ}
            out[s.attrib['name']]=cells
        return out
