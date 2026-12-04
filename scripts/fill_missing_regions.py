"""Fill only null administrative series from the original monthly grid.

Run by the data owner. Existing non-null values are never recalculated or changed.
Low coverage results remain explicitly marked as grid-sample estimates.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np
import xarray as xr
from affine import Affine

from build_data import (DEFAULT_SOURCE, DEFAULT_UNRAR, annual_netcdf,
                        read_boundaries, grid_info, make_zones, add_totals, process_year)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data/processed/rainfall_admin.json'


def main() -> None:
    parser = argparse.ArgumentParser(description='只补现有结果中缺值的行政区')
    parser.add_argument('--source', type=Path, default=DEFAULT_SOURCE)
    parser.add_argument('--unrar', type=Path, default=DEFAULT_UNRAR)
    parser.add_argument('--scratch', type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument('--plan', action='store_true', help='只列出补算范围，不读取原始压缩包')
    args = parser.parse_args()
    audit = json.loads((ROOT / 'reports/grid-alignment-audit.json').read_text(encoding='utf-8'))
    if not audit['all_sample_centers_inside_regions'] or audit['source_lat_ascending']:
        raise RuntimeError('格网对齐审计未通过；停止补值，须复查并考虑全量重算')
    original_bytes = DATA.read_bytes()
    stats = json.loads(original_bytes)
    years = range(stats['start_year'], stats['end_year'] + 1)
    missing = [r for level in ('provinces', 'subregions') for r in stats[level]
               if any(r['annual'][str(y)]['precipitation_mm'] is None for y in years)]
    if not missing:
        print('没有需要补算的地区')
        return
    if args.plan:
        print(f'只补 {len(missing)} 个地区：' + '、'.join(r['name'] for r in missing))
        print('现有非空年份值保持不变；所有年份的原始月格网需读取一次。')
        return
    missing_codes = {r['code'] for r in missing}
    boundary_files = [ROOT / 'data/boundaries/provinces.geojson', ROOT / 'data/boundaries/subregions.geojson']
    levels = []
    for level, file in zip(('provinces', 'subregions'), boundary_files):
        records, geoms = read_boundaries(file, child=level == 'subregions')
        pairs = [(rec, geom) for rec, geom in zip(records, geoms) if rec['code'] in missing_codes]
        levels.append(pairs)
    signature = hashlib.sha256(original_bytes + b''.join(f.read_bytes() for f in boundary_files)).hexdigest()[:16]
    checkpoint = ROOT / 'data/processed/checkpoints' / ('missing-' + signature)
    checkpoint.mkdir(parents=True, exist_ok=True)
    zones = denominators = reference_lon = reference_lat = None
    for year in years:
        cache = checkpoint / f'year_{year}.json'
        if cache.is_file():
            level_values = json.loads(cache.read_text(encoding='utf-8'))
            print(f'使用缺值补算检查点 {year} 年', flush=True)
        else:
            print(f'正在补算 {year} 年的 {len(missing)} 个缺值地区...', flush=True)
            with annual_netcdf(args.source, args.unrar, args.scratch, year) as path:
                with xr.open_dataset(path, decode_cf=False, mask_and_scale=False) as dataset:
                    lon, lat_raw, flip_lat = grid_info(dataset, year)
                    lat = lat_raw[::-1] if flip_lat else lat_raw
                    if reference_lon is None:
                        reference_lon, reference_lat = lon.copy(), lat.copy()
                        dx, dy = lon[1] - lon[0], lat[1] - lat[0]
                        transform = Affine.translation(lon[0] - dx/2, lat[0] - dy/2) * Affine.scale(dx, dy)
                        shape = (len(lat), len(lon))
                        zones = [make_zones([geom for _, geom in pairs], shape, transform) for pairs in levels]
                        weights = np.cos(np.deg2rad(lat)).astype(np.float64)
                        denominators = [np.zeros(len(pairs) + 1) for pairs in levels]
                        for i in range(2):
                            add_totals(zones[i], weights, denominators[i], 0, len(lat))
                    elif not (np.allclose(lon, reference_lon, rtol=0, atol=1e-6)
                              and np.allclose(lat, reference_lat, rtol=0, atol=1e-6)):
                        raise RuntimeError(f'{year} 年格网坐标变化；停止补算，须全量核查')
                    # Any positive valid area is retained; coverage controls the public caveat.
                    level_values = process_year(dataset, flip_lat, lat, zones, denominators, 0.000001)
            cache.write_text(json.dumps(level_values, ensure_ascii=False), encoding='utf-8')
        for pairs, values in zip(levels, level_values):
            for (record, _), value in zip(pairs, values):
                target = next(r for level in ('provinces', 'subregions') for r in stats[level]
                              if r['code'] == record['code'])['annual'][str(year)]
                if target['precipitation_mm'] is None:
                    if value['precipitation_mm'] is None:
                        raise RuntimeError(f'{year} 年 {record["name"]} 仍无有效格网；未写出结果')
                    target['precipitation_mm'] = value['precipitation_mm']
                    target['coverage'] = value['coverage']
                    target['data_quality'] = 'grid_sample_estimate' if value['coverage'] < 0.9 else 'area_mean'
    from build_data import period_value
    for level in ('provinces', 'subregions'):
        for record in stats[level]:
            if record['code'] not in missing_codes:
                continue
            a, b = stats['period_a'], stats['period_b']
            record['period_a_mm_per_year'] = period_value(record['annual'], *a)
            record['period_b_mm_per_year'] = period_value(record['annual'], *b)
            record['change_mm_per_year'] = round(record['period_b_mm_per_year'] - record['period_a_mm_per_year'], 2)
    stats['supplement_note'] = 'Formerly null regions use valid-grid means; see annual coverage and data_quality. Existing non-null values unchanged.'
    backup = DATA.with_name('rainfall_admin.before_missing_fill.json')
    if not backup.exists():
        backup.write_bytes(original_bytes)
    temp = DATA.with_suffix('.json.tmp')
    temp.write_text(json.dumps(stats, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    temp.replace(DATA)
    report_path = ROOT / 'precipitation/output/missing_fill_report.json'
    report_path.write_text(json.dumps({
        'method': 'original monthly grid; grid-center assignment; cosine-latitude area weighting',
        'year_range': [stats['start_year'], stats['end_year']],
        'filled_region_codes': sorted(missing_codes),
        'existing_non_null_values_changed': False,
        'low_coverage_interpretation': 'valid-grid mean, not full-region precipitation',
        'alignment_audit': 'reports/grid-alignment-audit.json',
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    from package_web import main as package_web
    package_web()
    print(f'已补 {len(missing)} 个地区；原有非空值不变；备份：{backup}')
    print(f'补值报告：{report_path}；网页数据已同步更新')


if __name__ == '__main__':
    main()
