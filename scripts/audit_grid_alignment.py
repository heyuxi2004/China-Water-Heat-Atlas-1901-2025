"""Read one NC sample and verify vector coordinates against raster cell centers.

This checks alignment only; it does not aggregate or rewrite precipitation values.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import xarray as xr
from affine import Affine
from shapely.geometry import Point, shape

from build_data import DEFAULT_SOURCE, DEFAULT_UNRAR, annual_netcdf, grid_info

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    boundaries = json.loads((ROOT / 'data/boundaries/provinces.geojson').read_text(encoding='utf-8'))['features']
    selected = [f for f in boundaries if f['properties']['code'] in ('110000', '310000', '440000', '630000', '810000')]
    print('Extracting 2025 metadata sample', flush=True)
    with annual_netcdf(DEFAULT_SOURCE, DEFAULT_UNRAR, Path(tempfile.gettempdir()), 2025) as nc:
        print('Opening NC', flush=True)
        with xr.open_dataset(nc, decode_cf=False, mask_and_scale=False) as dataset:
            print('Reading coordinates', flush=True)
            lon, lat_raw, flip_lat = grid_info(dataset, 2025)
            lat = lat_raw[::-1] if flip_lat else lat_raw
            dx, dy = float(lon[1] - lon[0]), float(lat[1] - lat[0])
            transform = Affine.translation(float(lon[0] - dx / 2), float(lat[0] - dy / 2)) * Affine.scale(dx, dy)
            checks = []
            for feature in selected:
                point = shape(feature['geometry']).representative_point()
                col_float, row_float = (~transform) * (point.x, point.y)
                row, col = int(np.floor(row_float)), int(np.floor(col_float))
                center_lon, center_lat = transform * (col + 0.5, row + 0.5)
                source_row = len(lat) - 1 - row if flip_lat else row
                check = {'region': feature['properties']['name'], 'point_lon_lat': [point.x, point.y],
                    'raster_row_col': [int(row), int(col)], 'source_row': int(source_row),
                    'cell_center_lon_lat': [float(center_lon), float(center_lat)],
                    'cell_center_inside_region': bool(shape(feature['geometry']).covers(Point(center_lon, center_lat)))}
                checks.append(check)
            report = {'year': 2025, 'shape': [int(len(lat)), int(len(lon))],
                'source_lat_ascending': bool(flip_lat), 'cell_size_degrees': [dx, dy],
                'first_cell_center': [float(lon[0]), float(lat[0])],
                'last_cell_center': [float(lon[-1]), float(lat[-1])],
                'transform': list(transform)[:6], 'checks': checks,
                'all_sample_centers_inside_regions': all(c['cell_center_inside_region'] for c in checks)}
    target = ROOT / 'reports/grid-alignment-audit.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Grid alignment audit: {target}; sample centers inside: {report["all_sample_centers_inside_regions"]}')


if __name__ == '__main__':
    main()
