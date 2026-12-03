"""Search Commons by verified English names for unfilled local landmarks."""
from __future__ import annotations

import json
import re
import time

from collect_region_photos import ROOT, clean, get_json, save_json

QUERIES = {
    '120117': 'Qilihai Wetland Tianjin',
    '120118': 'Tuanbo Lake Tianjin',
    '150300': 'Wuhai Lake Inner Mongolia',
    '150500': 'Daqinggou Tongliao',
    '210400': 'Hetu Ala Fushun',
    '210900': 'Haitangshan Fuxin',
    '220800': 'Xianghai Nature Reserve Baicheng',
    '222400': 'Changbai Mountain Jilin',
    '230300': 'Xingkai Lake Jixi',
    '230900': 'Taoshan Reservoir Qitaihe',
    '310120': 'Fengxian Bay Forest Park Shanghai',
    '321200': 'Qinhu Wetland Taizhou',
    '340600': 'Xiangshan Park Huaibei',
    '370300': 'Zhoucun Ancient Commercial City',
    '421300': 'Tomb of Marquis Yi of Zeng',
    '429006': 'Lu Yu Memorial Garden Tianmen',
    '440900': 'Fangji Island Maoming',
    '441800': 'Lianzhou Underground River',
    '450400': 'Longmu Temple Wuzhou',
    '450700': 'Sanniang Bay Qinzhou',
    '451000': 'Baise Uprising Memorial Hall',
    '469006': 'Dongshan Ridge Wanning',
    '469007': 'Yulinzhou Dongfang Hainan',
    '469021': 'Wenbi Peak Dingan Hainan',
    '469026': 'Qizi Bay Changjiang Hainan',
    '469029': 'Yanoda Rainforest Hainan',
    '500104': 'Yidu Ancient Town Chongqing Dadukou',
    '500114': 'Zhuoshui Ancient Town Qianjiang',
    '500151': 'Anju Ancient Town Tongliang',
    '500243': 'Chiyou Jiuli City Pengshui',
    '511000': 'Neijiang page banner',
    '511900': 'Guangwu Mountain Bazhong',
    '530300': 'Jiulong Waterfalls Qujing',
    '530800': 'Jingmai Mountain Pu er',
    '540600': 'Tangra Yumco Nagqu',
    '610200': 'Yaowangshan Tongchuan',
    '611000': 'Niubeiliang Shangluo banner',
    '620800': 'Kongtong Mountain Pingliang',
    '632500': '202606 Erlangjian Scenic Area Qinghai Lake',
    '632700': 'Jiegu Monastery Yushu',
    '653000': 'Karakul Lake Xinjiang',
    '810008': 'Wong Tai Sin Temple Hong Kong',
    '810010': 'Tsing Ma Bridge Hong Kong',
    '810012': 'Hong Kong Wetland Park',
    '810013': 'Lung Yeuk Tau Heritage Trail',
    '810015': 'High Island Reservoir',
    '810016': 'Che Kung Temple Sha Tin',
    '820001': 'Portas do Cerco Macau',
    '820008': 'Chapel of St Francis Xavier Coloane',
}


def main() -> None:
    missing = set(json.loads((ROOT / 'reports/photo-coverage.json').read_text(encoding='utf-8'))['missing_codes'])
    primary = json.loads((ROOT / 'reports/photo-candidates.json').read_text(encoding='utf-8'))
    path = ROOT / 'reports/photo-english-results.json'
    found = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    for index, (code, query) in enumerate(QUERIES.items()):
        if code not in missing or code in found:
            continue
        try:
            result = get_json('https://commons.wikimedia.org/w/api.php', {
                'action': 'query', 'generator': 'search', 'gsrsearch': query,
                'gsrnamespace': 6, 'gsrlimit': 15, 'prop': 'imageinfo',
                'iiprop': 'url|mime|size|extmetadata', 'iiurlwidth': 500,
                'iiextmetadatafilter': 'Artist|LicenseShortName|LicenseUrl|ImageDescription',
            })
            options = []
            for page in result.get('query', {}).get('pages', {}).values():
                info = page.get('imageinfo', [{}])[0]
                meta = info.get('extmetadata', {})
                license_name = clean(meta.get('LicenseShortName', {}).get('value'))
                if info.get('mime') not in ('image/jpeg', 'image/png', 'image/webp') or not re.search(r'CC|Public domain|PD-', license_name, re.I):
                    continue
                if re.search(r'map|satellite|flag|diagram|locator|地图|地圖|卫星|示意图', page['title'], re.I):
                    continue
                options.append({'title': page['title'], 'source': info.get('descriptionurl'),
                    'thumbnail': info.get('thumburl') or info.get('url'),
                    'description': clean(meta.get('ImageDescription', {}).get('value'))[:1500],
                    'artist': clean(meta.get('Artist', {}).get('value')),
                    'license': license_name, 'license_url': meta.get('LicenseUrl', {}).get('value'),
                    'width': info.get('width'), 'height': info.get('height'), 'mime': info['mime']})
            found[code] = {'city': primary[code]['city'], 'landmark': primary[code]['landmark'],
                           'query': query, 'options': options}
        except Exception as exc:
            found[code] = {'city': primary[code]['city'], 'landmark': primary[code]['landmark'],
                           'query': query, 'error': str(exc)}
        save_json(path, found)
        if index % 10 == 0:
            print(f'English search {index + 1}/{len(QUERIES)}', flush=True)
        time.sleep(1)
    print('English search complete', flush=True)


if __name__ == '__main__':
    main()
