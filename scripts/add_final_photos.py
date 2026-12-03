"""Publish the final manually reviewed local attraction photographs."""

import json
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "reports" / "photo-new-review"
PHOTOS = ROOT / "assets" / "photos"
MANIFEST = ROOT / "reports" / "photo-user-curated.json"

# code, city, landmark, reviewed file, source page, title, artist, license
ITEMS = [
    ("361000", "抚州市", "文昌里", "361000b.jpg", "https://you.ctrip.com/sight/fuzhou875/4683348.html", "抚州文昌里夜景", "携程用户供图", "旅游平台景点图片；未声明开放许可"),
    ("440900", "茂名市", "放鸡岛", "440900b.jpg", "https://dp.pconline.com.cn/dphoto/list_2515483.html", "茂名放鸡岛风光摄影", "木皮光影", "摄影网站图片；未声明开放许可"),
    ("441800", "清远市", "连州地下河", "441800.jpg", "https://www.eco.gov.cn/news_info/40372.html", "连州地下河景观", "原网页未署名", "网站文旅图片；未声明开放许可"),
    ("450700", "钦州市", "三娘湾", "450700.jpg", "https://you.ctrip.com/travels/qinzhou697/4015332.html", "钦州三娘湾海滨", "携程用户供图", "旅游平台景点图片；未声明开放许可"),
    ("450800", "贵港市", "桂平西山龙华寺", "450800b.jpg", "https://www.sohu.com/a/794031516_393023", "桂平西山龙华寺", "原网页未署名", "媒体文旅图片；未声明开放许可"),
    ("469021", "定安县", "文笔峰", "469021.jpg", "https://you.ctrip.com/sight/dingan2021/131946.html", "定安文笔峰", "携程用户供图", "旅游平台景点图片；未声明开放许可"),
    ("469022", "屯昌县", "木色湖", "469022.jpg", "https://www.weather.com.cn/hainan/gqtj/3174917_list.shtml", "屯昌木色湖", "中国天气网海南站", "媒体文旅图片；未声明开放许可"),
    ("469025", "白沙黎族自治县", "白沙陨石坑茶园", "469025d.jpg", "https://news.iqilu.com/shandong/yuanchuang/2024/1122/5746726.shtml", "海南农垦白沙茶叶园", "齐鲁网", "媒体文旅图片；未声明开放许可"),
    ("469026", "昌江黎族自治县", "棋子湾", "469026.jpg", "https://en.hainan.gov.cn/englishsite/Cities/202506/437a35a06020475fb2a0b6c8afcf73b2.shtml?ddtab=true", "昌江棋子湾风光", "VCG", "海南省政府网站图片；未声明开放许可"),
    ("620300", "金昌市", "紫金花海", "620300b.jpg", "https://you.ctrip.com/sight/jinchang832/5635400.html", "金昌紫金花海", "携程用户供图", "旅游平台景点图片；未声明开放许可"),
    ("659010", "胡杨河市", "胡杨河市城市风光", "659010b.jpg", "https://www.huyangnet.cn/content/2023-06/05/content_1785881.html", "航拍七师胡杨河市", "徐昌政", "媒体文旅图片；未声明开放许可"),
]


def main() -> None:
    records = json.loads(MANIFEST.read_text(encoding="utf-8"))
    existing = {item["code"]: index for index, item in enumerate(records)}
    PHOTOS.mkdir(parents=True, exist_ok=True)
    for code, city, landmark, filename, source, title, artist, license_name in ITEMS:
        image_path = REVIEW / filename
        if not image_path.is_file():
            raise FileNotFoundError(image_path)
        output = PHOTOS / f"official-{code}.jpg"
        with Image.open(image_path) as original:
            picture = original.convert("RGB")
            picture.thumbnail((1600, 1200), Image.Resampling.LANCZOS)
            picture.save(output, "JPEG", quality=85, optimize=True)
        record = {
            "code": code,
            "city": city,
            "landmark": landmark,
            "file": f"./assets/photos/official-{code}.jpg",
            "title": title,
            "source": source,
            "artist": artist,
            "license": license_name,
            "license_url": None,
            "public_credit": False,
        }
        if code in existing:
            records[existing[code]] = record
        else:
            records.append(record)
        print(f"{code} {city}: {landmark}")
    MANIFEST.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
