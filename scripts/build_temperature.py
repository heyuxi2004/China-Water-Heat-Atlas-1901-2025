"""User-run annual temperature aggregation; never edits the source archives.

Run a one-year pilot first, then the full 1901-2025 build. Per-year checkpoints
allow a stopped run to resume. This script does not change rainfall data or UI.
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from build_data import add_totals, make_zones, read_boundaries


ROOT = Path(__file__).resolve().parent.parent
SOURCE = Path(r"D:\China_Tmp_1901_2025_from_CRUv4.10")
UNRAR = Path(r"C:\Program Files\WinRAR\UnRAR.exe")
VERSION = "temperature-admin-day-weighted-v1"


@contextmanager
def extracted_year(source: Path, unrar: Path, scratch: Path, year: int):
    archive = source / f"tmp_{year}.rar"
    member = f"tmp_{year}.nc"
    with tempfile.TemporaryDirectory(prefix=f"tmp-{year}-", dir=scratch) as folder:
        result = subprocess.run(
            [str(unrar), "e", "-o-", "-inul", str(archive), member, folder],
            capture_output=True, text=True, errors="replace", check=False,
        )
        path = Path(folder) / member
        if result.returncode or not path.is_file():
            raise RuntimeError(f"{archive.name} 解压失败：{(result.stderr or result.stdout).strip()}")
        yield path


def grid_info(dataset, year):
    import numpy as np

    if "tmp" not in dataset or tuple(dataset["tmp"].dims) != ("time", "lat", "lon"):
        raise ValueError(f"{year} 年缺少 tmp(time,lat,lon)")
    variable = dataset["tmp"]
    if variable.dtype != np.dtype("int16") or variable.shape[0] != 12:
        raise ValueError(f"{year} 年气温变量必须是 12 个月的 int16")
    if str(variable.attrs.get("unit", "")).strip() != "0.1 degree centigrade":
        raise ValueError(f"{year} 年气温单位异常：{variable.attrs.get('unit')}")
    if float(variable.attrs.get("missing_value", 0)) != -32768:
        raise ValueError(f"{year} 年气温缺测编码异常")
    if str(dataset["time"].attrs.get("unit", "")) != f"{year}.01-{year}.12":
        raise ValueError(f"{year} 年时间属性异常")
    time = np.asarray(dataset["time"].values)
    if time.size != 12 or not np.all(np.diff(time) > 0):
        raise ValueError(f"{year} 年时间坐标异常")
    lon = np.asarray(dataset["lon"].values)
    lat = np.asarray(dataset["lat"].values)
    for name, values in (("lon", lon), ("lat", lat)):
        if values.size < 2 or not np.isfinite(values).all():
            raise ValueError(f"{year} 年 {name} 坐标异常")
        steps = np.diff(values)
        if not np.allclose(steps, steps[0], rtol=0, atol=1e-6):
            raise ValueError(f"{year} 年 {name} 不是等间距格网")
    if lon[1] <= lon[0]:
        raise ValueError(f"{year} 年经度不是递增坐标")
    return lon, lat, bool(lat[1] > lat[0])


def aggregate_year(dataset, year, flip_lat, lat, zones, denominators):
    import numpy as np

    variable = dataset["tmp"]
    rows, cols = len(lat), dataset.sizes["lon"]
    weights = np.cos(np.deg2rad(lat)).astype(np.float64)
    days = np.array([calendar.monthrange(year, m)[1] for m in range(1, 13)], dtype=np.float32)
    weighted_sum = [np.zeros(len(den), dtype=np.float64) for den in denominators]
    valid_area = [np.zeros(len(den), dtype=np.float64) for den in denominators]
    for row in range(0, rows, 128):
        end = min(rows, row + 128)
        source_slice = slice(rows - end, rows - row) if flip_lat else slice(row, end)
        annual = np.zeros((end - row, cols), dtype=np.float32)
        valid = np.ones(annual.shape, dtype=bool)
        for month, day_count in enumerate(days):
            raw = np.asarray(variable.isel(time=month, lat=source_slice).values)
            if flip_lat:
                raw = raw[::-1]
            good = raw != -32768
            valid &= good
            annual += np.where(good, raw.astype(np.float32) * (0.1 * day_count), 0)
        annual /= float(days.sum())
        row_weights = np.broadcast_to(weights[row:end, None], annual.shape)
        for level, zone in enumerate(zones):
            block = zone[row:end]
            selected = valid & (block > 0)
            indices = block[selected]
            valid_area[level] += np.bincount(
                indices, weights=row_weights[selected], minlength=len(denominators[level])
            )
            weighted_sum[level] += np.bincount(
                indices, weights=(annual * row_weights)[selected],
                minlength=len(denominators[level]),
            )
    output = []
    for level, denominator in enumerate(denominators):
        values = []
        for index in range(1, len(denominator)):
            area = valid_area[level][index]
            coverage = float(area / denominator[index]) if denominator[index] > 0 else 0.0
            value = float(weighted_sum[level][index] / area) if area > 0 else None
            values.append({
                "temperature_c": round(value, 2) if value is not None else None,
                "coverage": round(min(coverage, 1.0), 4),
                "data_quality": (
                    "no_valid_grid" if value is None else
                    "grid_sample_estimate" if coverage < 0.9 else "observed_grid"
                ),
            })
        output.append(values)
    return output


def write_json_atomic(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(path)


def build(args) -> None:
    import numpy as np
    import xarray as xr
    from affine import Affine

    if not 1901 <= args.start_year <= args.end_year <= 2025:
        raise ValueError("年份必须在 1901—2025 之间")
    source, scratch, unrar = args.source.resolve(), args.scratch.resolve(), args.unrar.resolve()
    for path in (source, scratch):
        if not path.is_dir():
            raise FileNotFoundError(f"目录不存在：{path}")
    if not unrar.is_file():
        raise FileNotFoundError(f"找不到 UnRAR：{unrar}")
    if shutil.disk_usage(scratch).free < 2 * 1024**3:
        raise RuntimeError(f"临时目录剩余空间不足 2 GiB：{scratch}")
    provinces, province_geoms = read_boundaries(args.provinces.resolve(), child=False)
    subregions, sub_geoms = read_boundaries(args.subregions.resolve(), child=True)
    if {item["parent_code"] for item in subregions} - {item["code"] for item in provinces}:
        raise ValueError("下一级边界包含未知省级代码")
    years = range(args.start_year, args.end_year + 1)
    for year in years:
        if not (source / f"tmp_{year}.rar").is_file():
            raise FileNotFoundError(f"缺少 tmp_{year}.rar")
    signature = hashlib.sha256()
    for material in (VERSION.encode(), str(source).encode(), args.provinces.read_bytes(), args.subregions.read_bytes()):
        signature.update(material)
    cache_dir = ROOT / "data" / "processed" / "checkpoints" / "temperature" / signature.hexdigest()[:16]
    cache_dir.mkdir(parents=True, exist_ok=True)
    results = [[dict(item, annual={}) for item in records] for records in (provinces, subregions)]
    zones = denominators = reference_lon = reference_lat = None
    for year in years:
        archive = source / f"tmp_{year}.rar"
        cache_file = cache_dir / f"year_{year}.json"
        cached = None
        if zones is not None and cache_file.is_file():
            candidate = json.loads(cache_file.read_text(encoding="utf-8"))
            if (candidate.get("archive_bytes") == archive.stat().st_size
                    and candidate.get("archive_mtime_ns") == archive.stat().st_mtime_ns):
                cached = candidate.get("levels")
        if cached is not None:
            print(f"使用 {year} 年检查点...", flush=True)
            values = cached
        else:
            print(f"正在处理 {year} 年...", flush=True)
            with extracted_year(source, unrar, scratch, year) as path:
                with xr.open_dataset(path, decode_cf=False, mask_and_scale=False) as dataset:
                    lon, raw_lat, flip_lat = grid_info(dataset, year)
                    lat = raw_lat[::-1] if flip_lat else raw_lat
                    if zones is None:
                        reference_lon, reference_lat = lon.copy(), lat.copy()
                        transform = (
                            Affine.translation(lon[0] - (lon[1] - lon[0]) / 2,
                                               lat[0] - (lat[1] - lat[0]) / 2)
                            * Affine.scale(lon[1] - lon[0], lat[1] - lat[0])
                        )
                        shape = (len(lat), len(lon))
                        zones = [make_zones(province_geoms, shape, transform),
                                 make_zones(sub_geoms, shape, transform)]
                        weights = np.cos(np.deg2rad(lat)).astype(np.float64)
                        denominators = [np.zeros(len(records) + 1, dtype=np.float64)
                                        for records in (provinces, subregions)]
                        for level in range(2):
                            add_totals(zones[level], weights, denominators[level], 0, len(lat))
                    elif not (np.array_equal(lon, reference_lon) and np.array_equal(lat, reference_lat)):
                        raise ValueError(f"{year} 年格网坐标与首年不同，已停止")
                    values = aggregate_year(dataset, year, flip_lat, lat, zones, denominators)
            write_json_atomic(cache_file, {
                "archive_bytes": archive.stat().st_size,
                "archive_mtime_ns": archive.stat().st_mtime_ns,
                "levels": values,
            })
        for level, records in enumerate(results):
            if len(values[level]) != len(records):
                raise ValueError(f"{year} 年检查点区域数量不匹配")
            for index, record in enumerate(records):
                record["annual"][str(year)] = values[level][index]
    output = args.output.resolve()
    payload = {
        "source": "中国1km分辨率逐月平均气温数据集（1901-2025）",
        "source_url": "https://data.tpdc.ac.cn/zh-hans/data/71ab4677-b66c-4fd1-a004-b2a541c4d5bf/",
        "start_year": args.start_year, "end_year": args.end_year,
        "units": {"annual": "°C"},
        "aggregation": "day-weighted mean of 12 monthly means; grid-center assignment and cosine-latitude spatial weighting",
        "provinces": results[0], "subregions": results[1],
    }
    write_json_atomic(output, payload)
    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "years": [args.start_year, args.end_year],
        "province_count": len(provinces), "subregion_count": len(subregions),
        "no_valid_grid": {level: sum(
            entry["data_quality"] == "no_valid_grid"
            for record in records for entry in record["annual"].values()
        ) for level, records in zip(("provinces", "subregions"), results)},
        "low_coverage_estimates": {level: sum(
            entry["data_quality"] == "grid_sample_estimate"
            for record in records for entry in record["annual"].values()
        ) for level, records in zip(("provinces", "subregions"), results)},
        "output": str(output), "output_bytes": output.stat().st_size,
        "checkpoint_directory": str(cache_dir),
    }
    write_json_atomic(args.report.resolve(), report)
    print(f"完成。气温统计：{output}\n质量报告：{args.report.resolve()}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="由用户运行的年度平均气温统计")
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--unrar", type=Path, default=UNRAR)
    parser.add_argument("--scratch", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("--provinces", type=Path, default=ROOT / "data" / "boundaries" / "provinces.geojson")
    parser.add_argument("--subregions", type=Path, default=ROOT / "data" / "boundaries" / "subregions.geojson")
    parser.add_argument("--start-year", type=int, default=1901)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "processed" / "temperature_admin.json")
    parser.add_argument("--report", type=Path, default=ROOT / "temperature" / "output" / "temperature-build-report.json")
    args = parser.parse_args()
    try:
        build(args)
        return 0
    except (FileNotFoundError, RuntimeError, OSError, ValueError, ImportError) as exc:
        print(f"处理失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
