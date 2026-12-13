"""Build mode-8 inputs from a dated inventory and explicit stand initialization assumptions."""
import argparse
import csv
import json
import math
import tempfile
from collections import defaultdict
from pathlib import Path
import subprocess
import sys

from validate_observation_mode import MODES, ROOT, load, validate


def read(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def build(obs, assumptions, output, mode, year):
    validate(mode, obs)
    if json.loads((assumptions/'MODE.json').read_text())['mode'] != mode:
        raise ValueError('Stand initialization assumptions must match the observation mode')
    catchment, = load(obs, 'catchment_metadata')
    stands = load(obs, 'forest_stands')
    trees = load(obs, 'forest_inventory')
    site_rows = read(assumptions/'ed22_sites.csv')
    patch_rows = read(assumptions/'ed22_patches.csv')
    mapping = read(assumptions/'stand_mapping.csv')
    by_stand = {r['stand_id']:r for r in mapping}
    sites = {r['sname']:r for r in site_rows}
    patches = {(r['sname'],r['pname']):r for r in patch_rows}
    if (set(by_stand) != {r['stand_id'] for r in stands}
        or len(stands) != len(mapping) or len(stands) != len(site_rows)
        or len(stands) != len(patch_rows) or {r['sname'] for r in mapping} != set(sites)
        or {(r['sname'],r['pname']) for r in mapping} != set(patches)):
        raise ValueError('Each stand requires a distinct site and patch mapping')
    for r in [*stands,*trees]:
        if int(r['observation_year']) != year:
            raise ValueError(f'Initialization requires an inventory and stand reconstruction dated {year}')
    for r in stands:
        m = by_stand[r['stand_id']]
        sites[m['sname']]['area'] = float(r['area_ha'])/float(catchment['area_ha'])
        age = float(r['stand_age']) if r['stand_age'] else year-int(r['establishment_year'])
        if not math.isfinite(age) or age < 0:
            raise ValueError('Invalid stand age')
        patches[m['sname'],m['pname']].update(time=year, age=age, area=1)
    plots = defaultdict(dict)
    for r in trees:
        areas = plots[r['stand_id']]
        area = float(r['plot_area_m2'])
        if areas.setdefault(r['plot_id'],area) != area:
            raise ValueError('Inconsistent within-plot sampling area')
    cohorts = []
    for i,r in enumerate(trees,1):
        m = by_stand[r['stand_id']]
        density = float(r['stems_per_ha'])
        area = float(r['plot_area_m2'])
        if r['record_type']=='individual_tree' and not math.isclose(density,10000/area,rel_tol=1e-5):
            raise ValueError('Individual-tree row must represent one stem in its plot')
        if density == 0:
            continue
        cohorts.append(dict(time=year,sname=m['sname'],pname=m['pname'],cname=f'c{i}',
                            dbh=r['dbh_cm'],height=r['height_m'] or 0,pft=r['pft'],
                            nplant=density/10000*area/sum(plots[r['stand_id']].values()),
                            bdead=0,balive=0,dummy1=0,dummy2=0))
    if not cohorts:
        raise ValueError('No positive-density cohorts')
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/'staging'
        stage.mkdir()
        result = Path(tmp)/'result'
        lat,lon = catchment['latitude'],catchment['longitude']
        domain = dict(run_name='inventory',start_time=f'{year}-01-01T00:00:00Z',end_time=f'{year}-01-02T00:00:00Z',
                      grid_type=1,grid_res=1,lat_min=lat,lat_max=lat,lon_min=lon,lon_max=lon,n_ed_region=0,n_poi=1,poi_lat=lat,poi_lon=lon)
        for name,rows in [('domain',[domain]),('ed22_sites',site_rows),('ed22_patches',patch_rows),('ed22_cohorts',cohorts)]:
            write(stage/f'{name}.csv',rows)
        subprocess.run([sys.executable,str(ROOT/'scripts/inputs/build_ed2_inputs_from_staged.py'),'build',
                        str(stage),str(result),'--region-name','inventory'],check=True,capture_output=True)
        # Deliver portable native files only. Generated namelist fragments reference the temporary build.
        (result/'inits').rename(output)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['observations','assumptions','output']:
        p.add_argument(name,type=Path)
    p.add_argument('--mode',choices=MODES,required=True)
    p.add_argument('--year',type=int,required=True)
    a=p.parse_args()
    build(a.observations,a.assumptions,a.output,a.mode,a.year)
