"""Collect licensed photo candidates for manual review; never process climate data."""
from __future__ import annotations
import json
import re
import time
import urllib.parse
import urllib.request
import urllib.error
import argparse
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'reports'/'photo-candidates.json'
HEADERS={'User-Agent':'UCASRainfallAtlas/1.0 (educational project; Wikimedia image attribution retained)'}

def save_json(path: Path, value: object) -> None:
    temporary=path.with_suffix(path.suffix+'.tmp')
    text=json.dumps(value,ensure_ascii=False,indent=2)
    for attempt in range(100):
        try:
            temporary.write_text(text,encoding='utf-8')
            temporary.replace(path)
            return
        except PermissionError:
            time.sleep(.2)
    raise PermissionError(f'Cannot update checkpoint: {path}')

def get_json(base: str, params: dict) -> dict:
    url=base+'?'+urllib.parse.urlencode(dict(format='json',maxlag=5,**params))
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=HEADERS),timeout=45) as response:
                data=json.load(response)
            if 'error' in data: raise RuntimeError(str(data['error']))
            return data
        except Exception as error:
            if attempt==4: raise
            retry=float(error.headers.get('Retry-After','60')) if isinstance(error,urllib.error.HTTPError) and error.code==429 else 3*(attempt+1)
            time.sleep(max(3,min(retry,180)))
    return {}

def clean(value: str | None) -> str:
    import html
    return html.unescape(re.sub('<[^>]+>','',str(value or ''))).strip()

def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument('--metadata-only',action='store_true')
    args=parser.parse_args()
    manifest=json.loads((ROOT/'assets/photos/manifest.json').read_text(encoding='utf-8-sig'))
    existing={r['code'] for r in manifest}
    shapes=json.loads((ROOT/'data/boundaries/subregions.geojson').read_text(encoding='utf-8'))['features']
    areas={str(f['properties']['code']):f['properties']['name'] for f in shapes}
    plan={}
    for line in (ROOT/'assets/photos/landmark-plan.txt').read_text(encoding='utf-8').splitlines():
        parts=line.strip().split('|')
        if len(parts)>=2 and parts[0] not in existing:
            plan[parts[0]]={'code':parts[0],'city':areas[parts[0]],'landmark':parts[-1],'wiki_title':parts[-1]}
    plan.get('810004',{}).update(landmark='浅水湾',wiki_title='浅水湾')
    plan.get('820001',{}).update(landmark='关闸',wiki_title='关闸')
    plan.get('500243',{}).update(landmark='蚩尤九黎城',wiki_title='蚩尤九黎城')
    candidates=json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    values=list(plan.values())
    for start in ([] if args.metadata_only else range(0,len(values),20)):
        batch=[r for r in values[start:start+20] if r['code'] not in candidates]
        if not batch: continue
        data=get_json('https://zh.wikipedia.org/w/api.php',{'action':'query','prop':'pageimages','piprop':'name|original','redirects':1,'converttitles':1,'titles':'|'.join(r['wiki_title'] for r in batch)})
        query=data.get('query',{})
        aliases={r['from']:r['to'] for kind in ('normalized','converted','redirects') for r in query.get(kind,[])}
        pages={p['title']:p for p in query.get('pages',{}).values()}
        for record in batch:
            title=record['wiki_title']
            for _ in range(5):
                if title not in aliases: break
                title=aliases[title]
            page=pages.get(title,{})
            image_name=page.get('pageimage')
            item=dict(record,article_title=title,article_url='https://zh.wikipedia.org/wiki/'+urllib.parse.quote(title),status='no_article_image')
            if image_name and not image_name.lower().endswith(('.svg','.gif','.pdf')):
                item.update(commons_title='File:'+image_name,status='needs_metadata')
            candidates[record['code']]=item
        save_json(OUT,candidates)
        print('Article candidates',min(start+20,len(values)),'/',len(values),flush=True)
        time.sleep(3)
    pending=[r for r in candidates.values() if r['status']=='needs_metadata']
    for start in range(0,len(pending),25):
        batch=pending[start:start+25]
        data=get_json('https://commons.wikimedia.org/w/api.php',{'action':'query','prop':'imageinfo','iiprop':'url|mime|size|extmetadata','iiurlwidth':500,'iiextmetadatafilter':'Artist|LicenseShortName|LicenseUrl|ImageDescription|ObjectName','titles':'|'.join(r['commons_title'] for r in batch)})
        pages={p['title'].replace('_',' '):p for p in data.get('query',{}).get('pages',{}).values()}
        for record in batch:
            info=pages.get(record['commons_title'].replace('_',' '),{}).get('imageinfo',[{}])[0]
            metadata=info.get('extmetadata',{})
            license_name=clean(metadata.get('LicenseShortName',{}).get('value'))
            mime=info.get('mime','')
            if mime not in ('image/jpeg','image/png','image/webp') or not re.search(r'CC|Public domain|PD-',license_name,re.I):
                record['status']='no_reusable_photo';continue
            record.update(thumbnail=info.get('thumburl') or info.get('url'),title=record['commons_title'],source=info.get('descriptionurl'),artist=clean(metadata.get('Artist',{}).get('value')),license=license_name,license_url=metadata.get('LicenseUrl',{}).get('value'),description=clean(metadata.get('ImageDescription',{}).get('value')),width=info.get('width'),height=info.get('height'),mime=mime,status='needs_download')
        save_json(OUT,candidates)
        print('Metadata',min(start+25,len(pending)),'/',len(pending),flush=True)
        time.sleep(2)
    pending=[r for r in candidates.values() if r['status']=='needs_download']
    for index,record in enumerate(pending):
        extension={'image/jpeg':'.jpg','image/png':'.png','image/webp':'.webp'}[record['mime']]
        relative='assets/photos/article-'+record['code']+extension
        try:
            request=urllib.request.Request(record['thumbnail'],headers=HEADERS)
            with urllib.request.urlopen(request,timeout=45) as response:
                content=response.read()
            if len(content)<1000: raise ValueError('image too small')
            (ROOT/relative).write_bytes(content)
            record.update(file='./'+relative,bytes=len(content),status='pending_visual_review')
        except Exception as error:
            record.update(status='download_failed',error=str(error))
        save_json(OUT,candidates)
        if index%20==0: print('Downloaded',index+1,'/',len(pending),flush=True)
        time.sleep(.7)
    from collections import Counter
    print(dict(Counter(r['status'] for r in candidates.values())),flush=True)

if __name__=='__main__':
    main()
