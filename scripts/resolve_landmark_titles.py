"""Resolve encyclopedia cross-language landmark titles in small API batches."""
import json,time
from collect_region_photos import ROOT,get_json

path=ROOT/'reports/photo-candidates.json'
records=json.loads(path.read_text(encoding='utf-8'))
target=ROOT/'reports/photo-english-titles.json'
english=json.loads(target.read_text(encoding='utf-8')) if target.exists() else {}
rows=[r for r in records.values() if r['code'] not in english]
for start in range(0,len(rows),20):
    batch=rows[start:start+20]
    data=get_json('https://zh.wikipedia.org/w/api.php',{'action':'query','prop':'langlinks','lllang':'en','lllimit':40,'redirects':1,'converttitles':1,'titles':'|'.join(r['wiki_title'] for r in batch)})
    q=data.get('query',{})
    aliases={r['from']:r['to'] for kind in ('normalized','converted','redirects') for r in q.get(kind,[])}
    pages={p['title']:p for p in q.get('pages',{}).values()}
    for r in batch:
        title=r['wiki_title']
        for _ in range(5):
            if title not in aliases:break
            title=aliases[title]
        links=pages.get(title,{}).get('langlinks',[])
        english[r['code']]=next((link['*'] for link in links if link['lang']=='en'),None)
    target.write_text(json.dumps(english,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Resolved English names',min(start+20,len(rows)),'/',len(rows),flush=True)
    time.sleep(3)
