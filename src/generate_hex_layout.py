"""Generate the 88-tile cartogram only on map refresh."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import hashlib, itertools
import requests
import geopandas as gpd
import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.affinity import translate
from scipy.optimize import linear_sum_assignment
from common import ROOT, validate_layout

URL='https://ebc.vic.gov.au/files/2021-boundaries/resources/New%20districts%20and%20regions%20-%20shapefile.zip'
SHA256='33a501267fac1d85f46e07ab4e347d574c780773a37c15ede36eb7e7a36ccbb8'
def get_boundaries():
    path=ROOT/'data/boundaries.zip'
    if not path.exists():
        r=requests.get(URL,timeout=(20,120)); r.raise_for_status()
        if hashlib.sha256(r.content).hexdigest()!=SHA256: raise ValueError('Boundary download differs from original ZIP')
        path.write_bytes(r.content)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=SHA256: raise ValueError('Boundary ZIP differs from original')
    return path

def gen_hex(h=1,off=(0,0),orig=(0,0)):
    w=2*h/3**.5
    pol=Polygon([(0,h/2),(w/4,h),(3*w/4,h),(w,h/2),(3*w/4,0),(w/4,0)])
    return translate(pol,orig[0]+3/4*w*off[0],orig[1]-h/2+h*(off[1]-(off[0]%2)/2))

def gen_grid(outline,divs):
    xmin,ymin,xmax,ymax=outline.bounds
    h=(ymax-ymin)/2; dh=h/2; best=None
    for _ in range(100):
        w=2*h/3**.5
        grid=gpd.GeoDataFrame(geometry=[gen_hex(h,(i,j),(xmin,ymin)) for i in range(int((xmax-xmin)/w*4/3+2)) for j in range(int((ymax-ymin)/h+2))])
        inside=grid.geometry.centroid.intersects(outline); n=int(inside.sum())
        if best is None or abs(n-divs)<best[0]: best=(abs(n-divs),grid,inside)
        if n==divs: return grid.loc[inside].reset_index(drop=True)
        if dh<h*1e-12: break
        h+=dh if n>divs else -dh; dh/=2
    _,grid,inside=best; centres=grid.geometry.centroid
    signed=np.where(inside,-centres.distance(outline.boundary),centres.distance(outline))
    return grid.iloc[np.argsort(signed)[:divs]].reset_index(drop=True)

def main():
    with TemporaryDirectory() as tmp:
        with ZipFile(get_boundaries()) as z: z.extractall(tmp)
        g=gpd.read_file(next(Path(tmp).rglob('*.shp'))).to_crs(3111)
    g['district']=g.DISTRICT.str.title()
    assert len(g)==88 and g.district.is_unique
    outline=g.geometry.buffer(10).simplify(10).union_all()
    closed=outline.buffer(5000).buffer(-5000)
    outline=shapely.union_all([Polygon(p.exterior) for p in shapely.get_parts(closed) if p.geom_type=='Polygon'])
    grid=gen_grid(outline,len(g))
    a=np.column_stack([g.geometry.centroid.x,g.geometry.centroid.y]); b=np.column_stack([grid.geometry.centroid.x,grid.geometry.centroid.y])
    ri,ci=linear_sum_assignment(np.sum(((a[:,None,:]-b[None,:,:])/1000)**2,axis=2)**4)
    t=gpd.GeoDataFrame(g.iloc[ri][['district']].reset_index(drop=True),geometry=grid.geometry.iloc[ci].reset_index(drop=True),crs=g.crs)
    xy=np.array([(v.x,v.y) for v in grid.geometry.centroid]); distances=np.linalg.norm(xy[:,None]-xy[None,:],axis=2)
    h=distances[distances>0].min(); q=np.rint((xy[:,0]-xy[0,0])/(h*np.sqrt(3)/2)).astype(int); s=np.rint((xy[:,1]-xy[0,1])/h-q/2).astype(int)
    occupied=set(zip(q,s)); assert len(occupied)==88
    neighbors=[(0,1),(0,-1),(1,0),(1,-1),(-1,0),(-1,1)]
    allcells=set(itertools.product(range(min(q)-1,max(q)+2),range(min(s)-1,max(s)+2)))
    def flood(start,allowed):
        seen=set(); stack=[start]
        while stack:
            z=stack.pop()
            if z in seen or z not in allowed: continue
            seen.add(z); stack.extend((z[0]+u,z[1]+v) for u,v in neighbors)
        return seen
    assert flood(next(iter(occupied)),occupied)==occupied
    assert flood((min(q)-1,min(s)-1),allcells-occupied)==allcells-occupied
    validate_layout(t)
    t.sort_values('district').to_file(ROOT/'data/hex_layout.geojson',driver='GeoJSON')

if __name__=='__main__': main()
