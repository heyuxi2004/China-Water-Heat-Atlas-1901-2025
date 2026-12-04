"""Inspect one temperature archive and compare its grid with precipitation.

This command reads NetCDF metadata and coordinate arrays only. It never reads
temperature or precipitation raster values, and removes temporary NC files.
"""

import argparse
import json
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import xarray as xr

from build_data import inspect_netcdf


ROOT = Path(__file__).resolve().parent.parent


def inspect_archive(source: Path, prefix: str, year: int, unrar: Path, scratch: Path):
    archive = source / f"{prefix}_{year}.rar"
    member = f"{prefix}_{year}.nc"
    if not archive.is_file():
        raise FileNotFoundError(f"找不到压缩包：{archive}")
    with tempfile.TemporaryDirectory(prefix=f"{prefix}-inspect-", dir=scratch) as temp:
        temporary_nc = Path(temp) / member
        result = subprocess.run(
            [str(unrar), "e", "-o-", "-inul", str(archive), member, str(temp)],
            capture_output=True, text=True, errors="replace", check=False,
        )
        if result.returncode or not temporary_nc.is_file():
            detail = (result.stderr or result.stdout).strip()
            raise RuntimeError(f"无法读取 {archive.name} 内的 {member}：{detail}")
        metadata = inspect_netcdf(temporary_nc)
        with xr.open_dataset(temporary_nc, decode_cf=False, mask_and_scale=False) as dataset:
            coordinates = {
                name: np.asarray(dataset[name].values).copy()
                for name in ("lat", "lon") if name in dataset
            }
        archive_info = {
            "archive": str(archive), "archive_bytes": archive.stat().st_size,
            "member": member, "netcdf_bytes": temporary_nc.stat().st_size,
            "metadata": metadata,
        }
    return archive_info, coordinates


def compare_coordinates(temperature: dict, precipitation: dict) -> dict:
    report = {}
    for name in ("lat", "lon"):
        a, b = temperature.get(name), precipitation.get(name)
        if a is None or b is None:
            report[name] = {"comparable": False, "reason": "坐标变量缺失"}
            continue
        same_shape = a.shape == b.shape
        report[name] = {
            "comparable": True,
            "temperature_size": int(a.size),
            "precipitation_size": int(b.size),
            "exactly_equal": bool(same_shape and np.array_equal(a, b)),
            "max_absolute_difference": (
                float(np.max(np.abs(a.astype(float) - b.astype(float))))
                if same_shape else None
            ),
            "temperature_start_end": [float(a[0]), float(a[-1])],
            "precipitation_start_end": [float(b[0]), float(b[-1])],
        }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="只检查一个年度气温 NC 的元数据和格网，不运行统计")
    parser.add_argument("--year", type=int, default=2025, choices=range(1901, 2026))
    parser.add_argument("--source", type=Path, default=Path(r"D:\China_Tmp_1901_2025_from_CRUv4.10"))
    parser.add_argument("--precip-source", type=Path, default=Path(r"D:\China_Pre_1901_2025_from_CRUv4.10"))
    parser.add_argument("--unrar", type=Path, default=Path(r"C:\Program Files\WinRAR\UnRAR.exe"))
    parser.add_argument("--scratch", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("--output", type=Path, default=ROOT / "temperature" / "output" / "temperature-inspection.json")
    args = parser.parse_args()
    source, precip_source = args.source.resolve(), args.precip_source.resolve()
    unrar, scratch, output = args.unrar.resolve(), args.scratch.resolve(), args.output.resolve()
    if not unrar.is_file():
        raise FileNotFoundError(f"找不到 UnRAR：{unrar}")
    if not scratch.is_dir():
        raise FileNotFoundError(f"临时目录不存在：{scratch}")
    if shutil.disk_usage(scratch).free < 2 * 1024**3:
        raise RuntimeError(f"临时目录至少需要 2 GiB 空闲空间：{scratch}")

    temperature_info, temperature_grid = inspect_archive(source, "tmp", args.year, unrar, scratch)
    precipitation_info, precipitation_grid = inspect_archive(precip_source, "pre", args.year, unrar, scratch)
    report = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "year": args.year,
        "inspection_type": "metadata and coordinate arrays only; climate raster values not loaded",
        "temperature": temperature_info,
        "precipitation": precipitation_info,
        "coordinate_comparison": compare_coordinates(temperature_grid, precipitation_grid),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"元数据报告已写入：{output}")
    print("气温变量与单位请查看报告中的 temperature.metadata.variables。")
    print("格网一致性请查看 coordinate_comparison。原始压缩包未修改；临时 NC 已清理。")


if __name__ == "__main__":
    main()
