"""Find Wikimedia Commons candidates for regions without a usable article photo."""
from __future__ import annotations
import json,re,time,urllib.request
from pathlib import Path
from collect_region_photos import ROOT,HEADERS,get_json,clean,save_json

def main() -> None:
    path=ROOT/'reports/photo-search-results.json'
    records=json.loads(path.read_text(encoding='utf-8')) if path.exists() else json.loads((ROOT/'reports/photo-candidates.json').read_text(encoding='utf-8'))
    decisions=json.loads((ROOT/'reports/photo-review-decisions.json').read_text(encoding='utf-8'))
    english_path=ROOT/'reports/photo-english-titles.json'
    english=json.loads(english_path.read_text(encoding='utf-8')) if english_path.exists() else {}
    overrides=json.loads((ROOT/'assets/photos/search-overrides.json').read_text(encoding='utf-8'))
    accepted=set(decisions.get('search_approved',[]))
    rejected=dict(decisions['rejected'],**decisions.get('search_rejected',{}))
    for code,reason in rejected.items():
        if code in records and code not in accepted:
            old=records[code].get('rejected_title')
            if not old or old==records[code].get('title'):
                records[code].update(status='rejected',rejection=reason,rejected_title=records[code].get('title'))
    pending=[r for r in records.values() if r['code'] not in accepted and r['status'] in ('no_article_image','no_reusable_photo','download_failed','rejected','search_no_photo','search_failed')]
    banned=r'(?i)(\bmap\b|locator|location|flag|logo|coat.of.arms|diagram|satellite|painting|postcard|\bplan\b|路线|地圖|地图|示意图|区位|行政区|卫星|卫星|徽|票|文物|拓片|雕塑局部)'
    for index,record in enumerate(pending):
        override=overrides.get(record['code'],{})
        if override.get('landmark'):record['landmark']=override['landmark']
        term=override.get('query') or english.get(record['code']) or record.get('search_term') or re.sub(r'\s*\([^)]*\)','',record['landmark'])
        try:
            data=get_json('https://commons.wikimedia.org/w/api.php',{'action':'query','generator':'search','gsrsearch':term,'gsrnamespace':6,'gsrlimit':8,'prop':'imageinfo','iiprop':'url|mime|size|extmetadata','iiurlwidth':500,'iiextmetadatafilter':'Artist|LicenseShortName|LicenseUrl|ImageDescription|ObjectName'})
            options=[]
            for page in data.get('query',{}).get('pages',{}).values():
                info=page.get('imageinfo',[{}])[0];meta=info.get('extmetadata',{})
                title=page['title'];license_name=clean(meta.get('LicenseShortName',{}).get('value'))
                description=clean(meta.get('ImageDescription',{}).get('value'))
                if info.get('mime') not in ('image/jpeg','image/png','image/webp') or not re.search(r'CC|Public domain|PD-',license_name,re.I):continue
                if re.search(banned,title) or info.get('width',0)<400 or info.get('height',0)<250:continue
                score=20*(term in title)+10*(term in description)+3*(record['city'].removesuffix('市') in description)+max(0,8-page.get('index',8))
                ratio=info.get('width',1)/info.get('height',1)
                if 1.2<ratio<2.5:score+=4
                options.append((score,page,info,meta,description,license_name))
            if not options:record['status']='search_no_photo'
            else:
                options.sort(key=lambda x:-x[0]);score,page,info,meta,description,license_name=options[0]
                record['alternatives']=[{'title':p['title'],'score':sc,'thumbnail':i.get('thumburl') or i.get('url'),'description':desc} for sc,p,i,m,desc,lic in options]
                ext={'image/jpeg':'.jpg','image/png':'.png','image/webp':'.webp'}[info['mime']]
                rel='assets/photos/search-'+record['code']+ext
                thumbnail=info.get('thumburl') or info['url']
                with urllib.request.urlopen(urllib.request.Request(thumbnail,headers=HEADERS),timeout=45) as response:content=response.read()
                (ROOT/rel).write_bytes(content)
                record.update(file='./'+rel,title=page['title'],source=info['descriptionurl'],artist=clean(meta.get('Artist',{}).get('value')),license=license_name,license_url=meta.get('LicenseUrl',{}).get('value'),description=description,thumbnail=thumbnail,bytes=len(content),status='pending_visual_review',search_query=term)
        except Exception as error:record.update(status='search_failed',error=str(error))
        save_json(path,records)
        if index%10==0:print('Commons search',index+1,'/',len(pending),flush=True)
        time.sleep(2)
    from collections import Counter
    print(dict(Counter(r['status'] for r in records.values())),flush=True)

if __name__=='__main__':main()
