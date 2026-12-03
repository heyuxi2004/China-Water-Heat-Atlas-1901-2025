"""Read-only checks of existing public data; never calculate or fill rainfall."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    source = ROOT / 'data/processed/rainfall_admin.json'
    data = json.loads(source.read_text(encoding='utf-8'))
    years = {str(y) for y in range(data['start_year'], data['end_year'] + 1)}
    issues: list[str] = []
    estimated_values = 0
    counts: dict[str, int] = {}
    entirely_missing: dict[str, list[str]] = {}
    for level, expected in [('provinces', 34), ('subregions', 475)]:
        rows = data[level]
        counts[level] = len(rows)
        if len(rows) != expected:
            issues.append(f'{level}: expected {expected} records, got {len(rows)}')
        codes = [str(row['code']) for row in rows]
        if len(codes) != len(set(codes)):
            issues.append(f'{level}: duplicate codes')
        entirely_missing[level] = []
        for row in rows:
            if set(row['annual']) != years:
                issues.append(f"{row['code']}: year keys differ from source period")
            if all(v.get('precipitation_mm') is None for v in row['annual'].values()):
                entirely_missing[level].append(row['name'])
            for year, record in row['annual'].items():
                value, coverage = record.get('precipitation_mm'), record.get('coverage')
                if value is not None and (not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
                    issues.append(f"{row['code']}/{year}: invalid precipitation")
                if coverage is not None and (not isinstance(coverage, (int, float)) or not math.isfinite(coverage) or not 0 <= coverage <= 1):
                    issues.append(f"{row['code']}/{year}: invalid coverage")
                if value is not None and (coverage is None or coverage < data['minimum_coverage']):
                    if record.get('data_quality') == 'grid_sample_estimate' and coverage is not None:
                        estimated_values += 1
                    else:
                        issues.append(f"{row['code']}/{year}: unmarked value below declared coverage threshold")
        boundary_file = 'provinces.geojson' if level == 'provinces' else 'subregions.geojson'
        shapes = json.loads((ROOT / 'data/boundaries' / boundary_file).read_text(encoding='utf-8'))
        boundary_codes = {str(f['properties']['code']) for f in shapes['features']}
        if boundary_codes != set(codes):
            issues.append(f'{level}: boundary and rainfall codes differ')
    files = [source, ROOT / 'data/boundaries/provinces.geojson',
             ROOT / 'data/boundaries/subregions.geojson',
             ROOT / 'data/processed/supplementary-observations.json']
    report = {
        'scope': 'structure and value checks only; not a map approval or raw-data quality certification',
        'period': [data['start_year'], data['end_year']], 'source_doi': data['source_doi'],
        'counts': counts, 'entirely_missing': entirely_missing,
        'low_coverage_grid_estimates': estimated_values,
        'issues': issues, 'passed': not issues,
        'sha256': {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        'national_map_compliance': 'NOT_APPROVED: authoritative standard-map comparison pending',
    }
    output = ROOT / 'reports/data-integrity-audit.json'
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: report[k] for k in ['period', 'counts', 'passed', 'low_coverage_grid_estimates']}, ensure_ascii=False))
    if issues:
        print(json.dumps({'issue_count': len(issues), 'examples': issues[:10]}, ensure_ascii=False))
    if issues:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
