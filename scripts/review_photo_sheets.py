"""Render contact sheets solely for visual QA of collected site assets."""
import json
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parent.parent
parser=argparse.ArgumentParser()
parser.add_argument('--search',action='store_true')
parser.add_argument('--city',action='store_true')
parser.add_argument('--location',action='store_true')
parser.add_argument('--english',action='store_true')
parser.add_argument('--broad',action='store_true')
parser.add_argument('--unreviewed',action='store_true')
args=parser.parse_args()
OUT=ROOT/'reports'/('photo-city-review' if args.city else 'photo-broad-review' if args.broad else 'photo-english-review' if args.english else 'photo-location-review' if args.location else 'photo-search-review' if args.search else 'photo-review')
OUT.mkdir(exist_ok=True)
if args.unreviewed:
    OUT=OUT/'unreviewed'
    OUT.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',12)
data=json.loads((ROOT/'reports'/('photo-city-articles.json' if args.city else 'photo-broad-selections.json' if args.broad else 'photo-english-selections.json' if args.english else 'photo-location-selections.json' if args.location else 'photo-search-results.json' if args.search else 'photo-candidates.json')).read_text(encoding='utf-8'))
rows=[dict(r,code=code) for code,r in data.items() if r.get('file') and r.get('status') in ('pending_visual_review','approved')]
if args.search:rows=[r for r in rows if r.get('search_query')]
if args.unreviewed:
    decisions=json.loads((ROOT/'reports/photo-review-decisions.json').read_text(encoding='utf-8'))
    prefix='city' if args.city else 'english' if args.english else 'location' if args.location else 'search' if args.search else ''
    approved_key=f'{prefix}_approved' if prefix else 'approved'
    rejected_key=f'{prefix}_rejected' if prefix else 'rejected'
    reviewed=set(decisions.get(approved_key,[])) | set(decisions.get(rejected_key,{}))
    rows=[r for r in rows if r['code'] not in reviewed]
rows.sort(key=lambda r:r['code'])
for start in range(0,len(rows),24):
    sheet=Image.new('RGB',(1200,1140),'white')
    draw=ImageDraw.Draw(sheet)
    for j,r in enumerate(rows[start:start+24]):
        x=(j%4)*300;y=(j//4)*190
        with Image.open(ROOT/r['file'].removeprefix('./')) as source:
            thumb=ImageOps.contain(source.convert('RGB'),(292,140))
        sheet.paste(thumb,(x+(292-thumb.width)//2,y))
        draw.text((x+3,y+141),r['code']+' '+r['city'],font=font,fill='black')
        draw.text((x+3,y+164),r.get('landmark',r.get('title',''))[:22],font=small,fill='#333333')
    sheet.save(OUT/f'sheet-{start//24+1:02}.jpg',quality=92)
print(f'{len(rows)} images; {(len(rows)+23)//24} sheets')
