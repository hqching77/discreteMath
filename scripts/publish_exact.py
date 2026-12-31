"""Regenerate the offline version with the exact study and embedded CSV downloads."""
import re,base64,csv,json
from pathlib import Path
def read(path):
    return Path(path).read_text(encoding='utf8')
def write(path,txt):
    Path(path).write_text(txt,encoding='utf8')
def inline_csv(m):
    src=Path(m.group(1))
    return 'download="'+src.name+'" href="data:text/csv;base64,'+base64.b64encode(src.read_bytes()).decode()+'"'
def inline_code(m):
    return '<script>\n'+read(m[1]).replace('</script>',r'<\/script>')+'\n</script>'
def page():
    html=read('index.html')
    html=re.sub('<script src="([^"]+)"></script>',inline_code,html)
    html=re.sub('<link rel="stylesheet" href="([^"]+)">',lambda m:'<style>'+read(m[1])+'</style>',html)
    html=re.sub('href="(results/[^"]+[.]csv)" download',inline_csv,html)
    assert 'script src=' not in html and 'href="results/' not in html
    write('report/考试排程_600图精确回溯动画.html',html)
if __name__=='__main__':page()
