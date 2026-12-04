"""User-run boundary preparation, precipitation inspection, and aggregation.

The script never downloads inputs or modifies the source archives. Run
prepare-boundaries on the reviewed DataV files before build.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_SOURCE = Path(r"D:\China_Pre_1901_2025_from_CRUv4.10")
DEFAULT_UNRAR = Path(r"C:\Program Files\WinRAR\UnRAR.exe")
DEFAULT_REPORT = Path(__file__).resolve().parent.parent / "precipitation" / "input" / "source-inspection.json"
DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "data" / "processed"
DEFAULT_BOUNDARIES = Path(__file__).resolve().parent.parent / "data" / "boundaries" / "raw-datav"
PIPELINE_VERSION = "admin-grid-v2"


def _gcj_delta(lon: float, lat: float) -> tuple[float, float]:
    """Return the standard GCJ-02 offset at a WGS84 coordinate."""
    import math

    if not (72.004 <= lon <= 137.8347 and 0.8293 <= lat <= 55.8271):
        return 0.0, 0.0
    x, y = lon - 105.0, lat - 35.0
    dlat = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
    dlat += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    dlat += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
    dlat += (160.0 * math.sin(y / 12.0 * math.pi) + 320.0 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
    dlon = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
    dlon += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    dlon += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
    dlon += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
    rad = lat / 180.0 * math.pi
    magic = 1.0 - 0.00669342162296594323 * math.sin(rad) ** 2
    sqrt_magic = math.sqrt(magic)
    return (
        dlon * 180.0 / (6378245.0 / sqrt_magic * math.cos(rad) * math.pi),
        dlat * 180.0 / (6378245.0 * (1.0 - 0.00669342162296594323) / (magic * sqrt_magic) * math.pi),
    )


def _gcj_to_wgs(lon: float, lat: float) -> list[float]:
    """Iteratively invert GCJ-02 for grid alignment; this is an approximation."""
    guess_lon, guess_lat = lon, lat
    for _ in range(5):
        delta_lon, delta_lat = _gcj_delta(guess_lon, guess_lat)
        guess_lon, guess_lat = lon - delta_lon, lat - delta_lat
    return [round(guess_lon, 7), round(guess_lat, 7)]


def _convert_coordinates(value: Any) -> Any:
    if isinstance(value, list) and len(value) >= 2 and all(isinstance(v, (int, float)) for v in value[:2]):
        return _gcj_to_wgs(float(value[0]), float(value[1])) + value[2:]
    return [_convert_coordinates(item) for item in value]


def _prepare_geometry(geom: dict[str, Any], code: str, repairs: list[dict[str, Any]]) -> dict[str, Any]:
    """Convert coordinates and repair source self-intersections conservatively."""
    from shapely.geometry import mapping, shape

    converted = {"type": geom["type"], "coordinates": _convert_coordinates(geom["coordinates"])}
    polygon = shape(converted)
    if polygon.is_empty or polygon.area <= 0:
        raise ValueError(f"{code} 的转换后面几何为空")
    if polygon.is_valid:
        return converted
    repaired = polygon.buffer(0)
    area_change = abs(repaired.area - polygon.area) / polygon.area
    if (repaired.is_empty or not repaired.is_valid
            or repaired.geom_type not in {"Polygon", "MultiPolygon"}
            or area_change > 0.001):
        raise ValueError(f"{code} 自相交修复不可靠；相对面积变化 {area_change:.4%}")
    repairs.append({"code": code, "area_change_fraction": round(area_change, 8)})
    return mapping(repaired)


def run_prepare_boundaries(args: argparse.Namespace) -> int:
    """Normalize downloaded DataV files without touching the raw copies."""
    source = args.input.resolve()
    output = args.output.resolve()
    root_path = source / "100000_full.json"
    if not root_path.is_file():
        raise FileNotFoundError(f"缺少全国省级文件：{root_path}")
    root = json.loads(root_path.read_text(encoding="utf-8-sig"))
    if root.get("type") != "FeatureCollection":
        raise ValueError("DataV 全国文件不是 FeatureCollection")
    provinces, subregions = [], []
    repairs: list[dict[str, Any]] = []
    names_without_children = []
    for feature in root["features"]:
        props = feature.get("properties") or {}
        code, name = str(props.get("adcode", "")), str(props.get("name", ""))
        if code == "100000_JD":
            continue  # 南海要素仅用于版图，不作为省级降水统计区。
        if not (len(code) == 6 and code.isdigit() and name):
            raise ValueError(f"省级要素代码或名称异常：{code} {name}")
        geom = feature.get("geometry") or {}
        if geom.get("type") not in {"Polygon", "MultiPolygon"}:
            raise ValueError(f"{code} 不是面几何")
        provinces.append({"type": "Feature", "properties": {"code": code, "name": name},
                          "geometry": _prepare_geometry(geom, code, repairs)})
        child_path = source / f"{code}_full.json"
        if not child_path.is_file():
            names_without_children.append(name)
            continue
        children = json.loads(child_path.read_text(encoding="utf-8-sig"))
        if children.get("type") != "FeatureCollection":
            raise ValueError(f"下一级文件不是 FeatureCollection：{child_path}")
        for child in children["features"]:
            cp = child.get("properties") or {}
            child_code, child_name = str(cp.get("adcode", "")), str(cp.get("name", ""))
            parent_code = str((cp.get("parent") or {}).get("adcode", ""))
            child_geom = child.get("geometry") or {}
            if not (child_code and child_name and parent_code == code):
                raise ValueError(f"{child_path.name} 的下级代码、名称或父级异常：{child_code}")
            if child_geom.get("type") not in {"Polygon", "MultiPolygon"}:
                raise ValueError(f"{child_code} 不是面几何")
            subregions.append({"type": "Feature", "properties": {
                "code": child_code, "name": child_name, "parent_code": code},
                "geometry": _prepare_geometry(child_geom, child_code, repairs)})
    if len(provinces) != 34:
        raise ValueError(f"预期 34 个省级区域，实际 {len(provinces)} 个")
    if names_without_children != ["台湾省"]:
        raise ValueError(f"下一级文件缺失情况与下载核查不符：{names_without_children}")
    if not subregions:
        raise ValueError("未读到下一级区域")
    output.mkdir(parents=True, exist_ok=True)
    meta = {"name": "EPSG:4326", "source": "DataV GeoAtlas / Amap",
            "conversion": "iterative approximate GCJ-02 to WGS84"}
    for filename, features in (("provinces.geojson", provinces), ("subregions.geojson", subregions)):
        payload = {"type": "FeatureCollection", "crs": meta, "features": features}
        (output / filename).write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    report = {"province_count": len(provinces), "subregion_count": len(subregions),
              "provinces_without_subregions": names_without_children,
              "repaired_self_intersections": repairs,
              "source": "https://geo.datav.aliyun.com/areas_v3/bound/",
              "coordinate_conversion": meta["conversion"],
              "caution": "Converted boundaries are approximate; visually verify the final national map."}
    (output / "boundary_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"边界已准备：{output}; 省级 {len(provinces)}，下一级 {len(subregions)}")
    print(f"已修复自相交面：{len(repairs)} 个；请保留报告供最终核对")
    print(f"缺少下一级文件的省级区域：{', '.join(names_without_children) or '无'}")
    return 0


def json_value(value: Any) -> Any:
    """Convert small NetCDF attributes to values suitable for a JSON report."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if hasattr(value, "tolist"):
        return json_value(value.tolist())
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value[:30]]
    return str(value)


def inspect_netcdf(path: Path) -> dict[str, Any]:
    try:
        import xarray as xr
    except ImportError as exc:
        raise RuntimeError(
            "当前 Python 环境没有 xarray。请先告诉我你使用的 Python 环境；"
            "不要自行更改原始数据或安装到未知环境。"
        ) from exc

    try:
        dataset = xr.open_dataset(path, decode_cf=False, mask_and_scale=False)
    except Exception as exc:
        raise RuntimeError(
            "xarray 无法打开样本 NC 文件。可能缺少对应 NetCDF 后端；"
            f"请把完整报错发给我。原始错误：{type(exc).__name__}: {exc}"
        ) from exc

    try:
        variables: dict[str, Any] = {}
        for name, variable in dataset.variables.items():
            variables[name] = {
                "dimensions": list(variable.dims),
                "shape": list(variable.shape),
                "dtype": str(variable.dtype),
                "attributes": {key: json_value(value) for key, value in variable.attrs.items()},
                "encoding": {
                    key: json_value(value)
                    for key, value in variable.encoding.items()
                    if key in {"source", "original_shape", "dtype", "_FillValue", "scale_factor", "add_offset"}
                },
            }
        return {
            "sizes": dict(dataset.sizes),
            "global_attributes": {
                key: json_value(value) for key, value in dataset.attrs.items()
            },
            "variables": variables,
        }
    finally:
        dataset.close()


def run_inspect(args: argparse.Namespace) -> int:
    source = args.source.expanduser().resolve()
    archive = source / f"pre_{args.year}.rar"
    unrar = args.unrar.expanduser().resolve()
    scratch = args.scratch.expanduser().resolve()
    output = args.output.expanduser().resolve()

    if not archive.is_file():
        raise FileNotFoundError(f"找不到年度压缩包：{archive}")
    if not unrar.is_file():
        raise FileNotFoundError(f"找不到 UnRAR 程序：{unrar}")
    if not scratch.is_dir():
        raise FileNotFoundError(f"临时目录不存在：{scratch}")
    free_bytes = shutil.disk_usage(scratch).free
    if free_bytes < 2 * 1024**3:
        raise RuntimeError(f"临时目录剩余空间不足 2 GiB：{scratch}")

    member = f"pre_{args.year}.nc"
    report: dict[str, Any] = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_directory": str(source),
        "archive": str(archive),
        "archive_bytes": archive.stat().st_size,
        "member": member,
        "inspection_type": "metadata_only; no precipitation arrays loaded",
    }
    with tempfile.TemporaryDirectory(prefix="pre-inspect-", dir=scratch) as temp_name:
        temp_dir = Path(temp_name)
        # Only one selected NC is extracted to a temporary directory. The
        # original RAR stays untouched, and TemporaryDirectory cleans up.
        command = [str(unrar), "e", "-o-", "-inul", str(archive), member, str(temp_dir)]
        result = subprocess.run(command, capture_output=True, text=True, errors="replace", check=False)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise RuntimeError(f"UnRAR 解压样本失败（退出码 {result.returncode}）：{detail}")
        sample = temp_dir / member
        if not sample.is_file():
            raise RuntimeError(f"压缩包没有产生预期文件：{member}")
        report["sample_netcdf_bytes"] = sample.stat().st_size
        report["netcdf"] = inspect_netcdf(sample)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"元数据报告已写入：{output}")
    print("原始压缩包未修改；临时解压文件已清理。")
    return 0


@contextmanager
def annual_netcdf(source: Path, unrar: Path, scratch: Path, year: int):
    """Temporarily extract exactly one year, then always remove the NC file."""
    archive = source / f"pre_{year}.rar"
    member = f"pre_{year}.nc"
    if not archive.is_file():
        raise FileNotFoundError(f"缺少年度压缩包：{archive}")
    with tempfile.TemporaryDirectory(prefix=f"pre-{year}-", dir=scratch) as temp_name:
        folder = Path(temp_name)
        result = subprocess.run(
            [str(unrar), "e", "-o-", "-inul", str(archive), member, str(folder)],
            capture_output=True, text=True, errors="replace", check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(f"{archive.name} 解压失败：{(result.stderr or result.stdout).strip()}")
        path = folder / member
        if not path.is_file():
            raise RuntimeError(f"{archive.name} 中未找到 {member}")
        yield path


def read_boundaries(path: Path, *, child: bool) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Read reviewed WGS84 GeoJSON; return metadata and geometries in order."""
    from shapely.geometry import shape

    if not path.is_file():
        raise FileNotFoundError(f"边界文件不存在：{path}")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if data.get("type") != "FeatureCollection" or not isinstance(data.get("features"), list):
        raise ValueError(f"边界文件必须为 GeoJSON FeatureCollection：{path}")
    crs = data.get("crs")
    if crs and "4326" not in json.dumps(crs):
        raise ValueError(f"边界坐标系未确认是 WGS84/EPSG:4326：{path}")
    records: list[dict[str, Any]] = []
    geometries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for feature in data["features"]:
        props = feature.get("properties") or {}
        code = str(props.get("code", "")).strip()
        name = str(props.get("name", "")).strip()
        parent = str(props.get("parent_code", "")).strip() if child else None
        geom = feature.get("geometry") or {}
        if not code or not name or (child and not parent):
            raise ValueError(f"{path.name} 存在缺少 code/name/parent_code 的要素")
        if code in seen:
            raise ValueError(f"{path.name} 的 code 重复：{code}")
        if geom.get("type") not in {"Polygon", "MultiPolygon"}:
            raise ValueError(f"{path.name} 的 {code} 不是面几何")
        if not shape(geom).is_valid:
            raise ValueError(f"{path.name} 的 {code} 面几何自相交；请重新运行 prepare-boundaries")
        seen.add(code)
        records.append({"code": code, "name": name, "parent_code": parent})
        geometries.append(geom)
    if not records:
        raise ValueError(f"边界文件没有要素：{path}")
    return records, geometries


def grid_info(dataset: Any, year: int) -> tuple[Any, Any, bool]:
    import numpy as np

    if "pre" not in dataset or tuple(dataset["pre"].dims) != ("time", "lat", "lon"):
        raise ValueError(f"{year} 年 NC 缺少 pre(time,lat,lon)")
    pre = dataset["pre"]
    if pre.dtype != np.dtype("int16") or pre.shape[0] != 12:
        raise ValueError(f"{year} 年 pre 应为 int16、12 个月")
    if str(pre.attrs.get("unit", "")).strip() != "0.1 mm":
        raise ValueError(f"{year} 年降水单位与样本不同：{pre.attrs.get('unit')}")
    if float(pre.attrs.get("missing_value", 0)) != -32768:
        raise ValueError(f"{year} 年缺测编码与样本不同")
    time_unit = str(dataset["time"].attrs.get("unit", ""))
    if str(year) not in time_unit:
        raise ValueError(f"{year} 年 time 属性异常：{time_unit}")
    time_values = np.asarray(dataset["time"].values)
    if time_values.size != 12 or not np.all(np.diff(time_values) > 0):
        raise ValueError(f"{year} 年时间坐标不是 12 个递增值")
    lon = np.asarray(dataset["lon"].values)
    lat = np.asarray(dataset["lat"].values)
    for name, coord in (("lon", lon), ("lat", lat)):
        step = np.diff(coord)
        if not np.isfinite(coord).all() or not np.allclose(step, step[0], rtol=0, atol=1e-6):
            raise ValueError(f"{year} 年 {name} 坐标不是等间距格网")
    if lon[1] <= lon[0]:
        raise ValueError(f"{year} 年经度坐标非递增")
    return lon, lat, bool(lat[1] > lat[0])


def make_zones(geometries: list[dict[str, Any]], shape: tuple[int, int], transform: Any) -> Any:
    from rasterio.features import rasterize
    import numpy as np

    return rasterize(
        ((geom, index) for index, geom in enumerate(geometries, start=1)),
        out_shape=shape, transform=transform, fill=0, dtype=np.int32,
        all_touched=False,
    )


def add_totals(zones: Any, weights: Any, totals: Any, first: int, last: int) -> None:
    import numpy as np

    for row in range(first, last, 128):
        end = min(last, row + 128)
        block = zones[row:end]
        row_weights = np.broadcast_to(weights[row:end, None], block.shape)
        totals += np.bincount(
            block.ravel(), weights=row_weights.ravel(), minlength=totals.size
        )


def process_year(
    dataset: Any, flip_lat: bool, lat: Any,
    zones: list[Any], denominators: list[Any], threshold: float,
) -> list[list[dict[str, Any]]]:
    import numpy as np

    pre = dataset["pre"]
    rows, cols = len(lat), dataset.sizes["lon"]
    weighted_sum = [np.zeros(len(den), dtype=np.float64) for den in denominators]
    valid_area = [np.zeros(len(den), dtype=np.float64) for den in denominators]
    weights = np.cos(np.deg2rad(lat)).astype(np.float64)
    for row in range(0, rows, 128):
        end = min(rows, row + 128)
        source_slice = slice(rows - end, rows - row) if flip_lat else slice(row, end)
        annual = np.zeros((end - row, cols), dtype=np.float32)
        valid = np.ones(annual.shape, dtype=bool)
        for month in range(12):
            raw = np.asarray(pre.isel(time=month, lat=source_slice).values)
            if flip_lat:
                raw = raw[::-1]
            good = raw != -32768
            valid &= good
            annual += np.where(good, raw.astype(np.float32) * 0.1, 0)
        weight_block = np.broadcast_to(weights[row:end, None], annual.shape)
        for level, zone in enumerate(zones):
            zone_block = zone[row:end]
            selected = valid & (zone_block > 0)
            indices = zone_block[selected]
            valid_area[level] += np.bincount(
                indices, weights=weight_block[selected], minlength=len(denominators[level])
            )
            weighted_sum[level] += np.bincount(
                indices, weights=(annual * weight_block)[selected],
                minlength=len(denominators[level]),
            )
    results: list[list[dict[str, Any]]] = []
    for level, den in enumerate(denominators):
        values = []
        for index in range(1, len(den)):
            coverage = float(valid_area[level][index] / den[index]) if den[index] > 0 else 0.0
            value = (
                float(weighted_sum[level][index] / valid_area[level][index])
                if coverage >= threshold and valid_area[level][index] > 0 else None
            )
            values.append({
                "precipitation_mm": round(value, 2) if value is not None else None,
                "coverage": round(min(coverage, 1.0), 4),
            })
        results.append(values)
    return results


def period_value(annual: dict[str, dict[str, Any]], begin: int, end: int) -> float | None:
    values = [annual[str(year)]["precipitation_mm"] for year in range(begin, end + 1)]
    if any(value is None for value in values):
        return None
    return round(sum(values) / len(values), 2)


def run_build(args: argparse.Namespace) -> int:
    import numpy as np
    import xarray as xr
    from affine import Affine

    if args.start_year > args.end_year:
        raise ValueError("start-year 不能晚于 end-year")
    a0, a1, b0, b1 = args.period_a[0], args.period_a[1], args.period_b[0], args.period_b[1]
    if not (args.start_year <= a0 <= a1 < b0 <= b1 <= args.end_year):
        raise ValueError("比较时段必须按顺序位于处理年份范围内，且互不重叠")
    if a1 - a0 != b1 - b0:
        raise ValueError("两个比较时段必须等长")
    if not 0 < args.min_coverage <= 1:
        raise ValueError("min-coverage 必须位于 (0,1]")
    source, unrar, scratch = args.source.resolve(), args.unrar.resolve(), args.scratch.resolve()
    for path in (source, scratch):
        if not path.is_dir():
            raise FileNotFoundError(f"目录不存在：{path}")
    if not unrar.is_file():
        raise FileNotFoundError(f"找不到 UnRAR：{unrar}")
    if shutil.disk_usage(scratch).free < 2 * 1024**3:
        raise RuntimeError(f"临时目录剩余空间不足 2 GiB：{scratch}")
    province_records, province_geoms = read_boundaries(args.provinces.resolve(), child=False)
    sub_records, sub_geoms = read_boundaries(args.subregions.resolve(), child=True)
    province_codes = {record["code"] for record in province_records}
    unknown = {record["parent_code"] for record in sub_records} - province_codes
    if unknown:
        raise ValueError(f"下一级区域存在未知 parent_code：{sorted(unknown)}")

    years = range(args.start_year, args.end_year + 1)
    for year in years:
        if not (source / f"pre_{year}.rar").is_file():
            raise FileNotFoundError(f"缺少 pre_{year}.rar")
    results = [
        dict(record, annual={}) for record in province_records
    ], [
        dict(record, annual={}) for record in sub_records
    ]
    zones: list[Any] | None = None
    denominators: list[Any] | None = None
    reference_lon = reference_lat = None
    signature = hashlib.sha256()
    signature.update(PIPELINE_VERSION.encode())
    signature.update(str(source).encode("utf-8"))
    signature.update(args.provinces.resolve().read_bytes())
    signature.update(args.subregions.resolve().read_bytes())
    signature.update(str(args.min_coverage).encode())
    cache_dir = args.output.resolve().parent / "checkpoints" / signature.hexdigest()[:16]
    cache_dir.mkdir(parents=True, exist_ok=True)
    for year in years:
        archive = source / f"pre_{year}.rar"
        cache_file = cache_dir / f"year_{year}.json"
        cached = None
        if zones is not None and cache_file.is_file():
            candidate = json.loads(cache_file.read_text(encoding="utf-8"))
            if (
                candidate.get("archive_bytes") == archive.stat().st_size
                and candidate.get("archive_mtime_ns") == archive.stat().st_mtime_ns
            ):
                cached = candidate.get("levels")
        if cached is not None:
            print(f"使用已校验的 {year} 年检查点...", flush=True)
            level_values = cached
        else:
            print(f"正在处理 {year} 年...", flush=True)
            with annual_netcdf(source, unrar, scratch, year) as path:
                with xr.open_dataset(path, decode_cf=False, mask_and_scale=False) as dataset:
                    lon, lat_raw, flip_lat = grid_info(dataset, year)
                    lat = lat_raw[::-1] if flip_lat else lat_raw
                    if reference_lon is None:
                        reference_lon, reference_lat = lon.copy(), lat.copy()
                        transform = (
                            Affine.translation(lon[0] - (lon[1] - lon[0]) / 2,
                                               lat[0] - (lat[1] - lat[0]) / 2)
                            * Affine.scale(lon[1] - lon[0], lat[1] - lat[0])
                        )
                        shape = (len(lat), len(lon))
                        zones = [
                            make_zones(province_geoms, shape, transform),
                            make_zones(sub_geoms, shape, transform),
                        ]
                        weights = np.cos(np.deg2rad(lat)).astype(np.float64)
                        denominators = [
                            np.zeros(len(records) + 1, dtype=np.float64)
                            for records in (province_records, sub_records)
                        ]
                        for level in range(2):
                            add_totals(zones[level], weights, denominators[level], 0, len(lat))
                    elif not (
                        np.allclose(lon, reference_lon, rtol=0, atol=1e-6)
                        and np.allclose(lat, reference_lat, rtol=0, atol=1e-6)
                    ):
                        raise ValueError(f"{year} 年格网坐标与首年不同，已停止")
                    assert zones is not None and denominators is not None
                    level_values = process_year(
                        dataset, flip_lat, lat, zones, denominators, args.min_coverage
                    )
            cache_payload = {
                "archive_bytes": archive.stat().st_size,
                "archive_mtime_ns": archive.stat().st_mtime_ns,
                "levels": level_values,
            }
            temporary_cache = cache_file.with_suffix(".tmp")
            temporary_cache.write_text(
                json.dumps(cache_payload, ensure_ascii=False), encoding="utf-8"
            )
            temporary_cache.replace(cache_file)
        for level, records in enumerate(results):
            for index, record in enumerate(records):
                record["annual"][str(year)] = level_values[level][index]

    for records in results:
        for record in records:
            first = period_value(record["annual"], a0, a1)
            second = period_value(record["annual"], b0, b1)
            record["period_a_mm_per_year"] = first
            record["period_b_mm_per_year"] = second
            record["change_mm_per_year"] = (
                round(second - first, 2) if first is not None and second is not None else None
            )
    payload = {
        "source": "Peng, S. (2020), 1-km monthly precipitation dataset for China",
        "source_doi": "https://doi.org/10.5281/zenodo.3114194",
        "source_directory": str(source),
        "start_year": args.start_year,
        "end_year": args.end_year,
        "units": {"annual": "mm/year", "change": "mm/year"},
        "period_a": [a0, a1], "period_b": [b0, b1],
        "minimum_coverage": args.min_coverage,
        "aggregation": "grid-center assignment and cosine-latitude area weighting",
        "provinces": results[0], "subregions": results[1],
    }
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    summary = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "output": str(output),
        "years_processed": [args.start_year, args.end_year],
        "province_count": len(province_records),
        "subregion_count": len(sub_records),
        "provinces_without_period_values": [
            record["name"] for record in results[0] if record["change_mm_per_year"] is None
        ],
        "subregions_without_period_values": [
            record["name"] for record in results[1] if record["change_mm_per_year"] is None
        ],
        "output_bytes": output.stat().st_size,
        "checkpoint_directory": str(cache_dir),
    }
    report = args.report.resolve()
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    status = output.parent / "status.json"
    status.write_text(json.dumps({
        "available": True,
        "start_year": args.start_year,
        "end_year": args.end_year,
        "data_file": output.name,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"完成。网页统计：{output}\n校验摘要：{report}", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="中国逐月降水数据：由用户运行的检查与构建入口")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare-boundaries", help="将已下载的 DataV 边界标准化为 WGS84 GeoJSON")
    prepare.add_argument("--input", type=Path, default=DEFAULT_BOUNDARIES)
    prepare.add_argument("--output", type=Path, default=DEFAULT_OUTPUT.parent / "boundaries")
    inspect = commands.add_parser("inspect", help="检查一个年度 NC 的元数据，不计算降水")
    inspect.add_argument("--year", type=int, default=2025, choices=range(1901, 2026))
    inspect.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    inspect.add_argument("--unrar", type=Path, default=DEFAULT_UNRAR)
    inspect.add_argument("--scratch", type=Path, default=Path(tempfile.gettempdir()))
    inspect.add_argument("--output", type=Path, default=DEFAULT_REPORT)
    build = commands.add_parser("build", help="逐年聚合省级和下一级区域降水")
    build.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    build.add_argument("--unrar", type=Path, default=DEFAULT_UNRAR)
    build.add_argument("--scratch", type=Path, default=Path(tempfile.gettempdir()))
    build.add_argument("--provinces", type=Path, required=True, help="经核验的省级 GeoJSON")
    build.add_argument("--subregions", type=Path, required=True, help="经核验的下一级 GeoJSON")
    build.add_argument("--start-year", type=int, default=1901)
    build.add_argument("--end-year", type=int, default=2025)
    build.add_argument("--period-a", type=int, nargs=2, default=[1961, 1990])
    build.add_argument("--period-b", type=int, nargs=2, default=[1991, 2020])
    build.add_argument("--min-coverage", type=float, default=0.9)
    build.add_argument("--output", type=Path, default=DEFAULT_OUTPUT / "rainfall_admin.json")
    build.add_argument("--report", type=Path, default=DEFAULT_OUTPUT.parent.parent / "precipitation" / "output" / "build_report.json")
    args = parser.parse_args()
    try:
        if args.command == "prepare-boundaries":
            return run_prepare_boundaries(args)
        if args.command == "inspect":
            return run_inspect(args)
        return run_build(args)
    except (FileNotFoundError, RuntimeError, OSError, ValueError, ImportError) as exc:
        print(f"检查失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
