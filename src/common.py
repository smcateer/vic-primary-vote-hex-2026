from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
PARTIES = ['coalition','labor','greens','one_nation','other']

def validate_layout(g):
    if len(g)!=88 or not g.district.is_unique or g.district.isna().any() or not g.geometry.is_valid.all() or g.geometry.is_empty.any() or g.crs is None:
        raise ValueError('Invalid 88-district geometry')

def validate_results(r,names):
    if len(r)!=88 or not r.district.is_unique or set(r.district)!=set(names):
        raise ValueError('District coverage mismatch')
    v=r[PARTIES].to_numpy(dtype=float)
    if not np.isfinite(v).all() or (v<0).any() or (v>100).any() or not np.allclose(v.sum(axis=1),100,atol=.06,rtol=0):
        raise ValueError('Invalid vote percentages')
