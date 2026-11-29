"""Render five maps from stored geometry and validated results."""
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import geopandas as gpd
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, Normalize
from matplotlib.path import Path as MplPath
from common import ROOT, validate_layout, validate_results

XYZ_TO_RGB=np.array([[3.2404542,-1.5371385,-.4985314],[-.9692660,1.8760108,.0415560],[.0556434,-.2040259,1.0572252]])
def lab_to_linear(L,C,angle):
    A=C*np.cos(np.deg2rad(angle)); B=C*np.sin(np.deg2rad(angle)); fy=(L+16)/116; f=np.array([fy+A/500,fy,fy-B/200]); d=6/29
    xyz=np.array([.95047,1,1.08883])*np.where(f>d,f**3,3*d*d*(f-4/29));return XYZ_TO_RGB@xyz
def lab_rgb(L,C,angle):
    lo=0.;hi=C
    for _ in range(28):
        mid=(lo+hi)/2; rgb=lab_to_linear(L,mid,angle)
        if np.all((rgb>=0)&(rgb<=1)):lo=mid
        else:hi=mid
    lin=np.clip(lab_to_linear(L,lo,angle),0,1);return np.where(lin<=.0031308,12.92*lin,1.055*lin**(1/2.4)-.055)
def palette(angle):
    vals=np.linspace(0,1,1024); return ListedColormap([lab_rgb(97-62*v,0 if angle is None else 85*v,angle or 0) for v in vals])
parties=[('coalition','Coalition',275),('labor','Labor',25),('greens','Greens',145),('one_nation','One Nation',65),('other','Other',None)]
norm=Normalize(0,60,clip=True)
wraps={'Broadmeadows':'Broad-\nmeadows','Williamstown':'Williams-\ntown','Sandringham':'Sandring-\nham','Thomastown':'Thomas-\ntown','South-West Coast':'South-West\nCoast','Narre Warren North':'Narre\nWarren\nNorth','Narre Warren South':'Narre\nWarren\nSouth','Cranbourne':'Cran-\nbourne'}
def label_for(name):
    if name in wraps:return wraps[name]
    return '\n'.join(name.split()) if ' ' in name else name
def draw_labels(fig,ax,t,cmap,col):
    fig.canvas.draw(); renderer=fig.canvas.get_renderer(); failures=[]
    for row in t.itertuples():
        poly=row.geometry; x,y=poly.centroid.coords[0]; height=poly.bounds[3]-poly.bounds[1]; value=getattr(row,col)
        L=97-62*min(value,60)/60; Y=((L+16)/116)**3 if L>8 else L/903.3; ink='white' if (1.05/(Y+.05))>((Y+.05)/.05) else '#000000'
        path=MplPath(ax.transData.transform(np.array(poly.exterior.coords))); center=ax.transData.transform((x,y)); pts=path.vertices; padded=MplPath(center+(pts-center)*.92)
        lines=label_for(row.district).split('\n'); n=len(lines)
        name_size=9.4; vote_size=10.6; step=.23 if n==2 else .19
        ys=[y+height*(.13+(n-1-2*i)*step/2) for i in range(n)]
        labels=[ax.text(x,yy,line,ha='center',va='center',fontsize=name_size,color=ink) for yy,line in zip(ys,lines)]
        labels.append(ax.text(x,y-height*(.30 if n==3 else .24),f'{value:.1f}%',ha='center',va='center',fontsize=vote_size,weight='bold',color=ink))
        for artist in labels:
            while True:
                bb=artist.get_window_extent(renderer=renderer); corners=np.array([[bb.x0,bb.y0],[bb.x0,bb.y1],[bb.x1,bb.y0],[bb.x1,bb.y1]])
                if padded.contains_points(corners).all():break
                if artist.get_fontsize()<=5.5: failures.append((row.district,artist.get_text()));break
                artist.set_fontsize(artist.get_fontsize()-.25)
        same_size=min(a.get_fontsize() for a in labels[:-1])
        for artist in labels[:-1]: artist.set_fontsize(same_size)
        boxes=[a.get_window_extent(renderer=renderer) for a in labels]
        assert not any(a.overlaps(b) for i,a in enumerate(boxes) for b in boxes[i+1:]),row.district
    assert not failures,failures
def main():
    O=ROOT/'maps'; O.mkdir(exist_ok=True)
    g=gpd.read_file(ROOT/'data/hex_layout.geojson').to_crs(3111)
    r=pd.read_csv(ROOT/'data/latest_results.csv')
    validate_layout(g); validate_results(r,g.district)
    t=g.merge(r,on='district',validate='one_to_one')
    meta=json.loads((ROOT/'data/metadata.json').read_text())
    if meta.get('fetched_at'):
        dt=datetime.fromisoformat(meta['fetched_at']).astimezone(ZoneInfo('Australia/Melbourne'))
        stamp='Data retrieved '+dt.strftime('%d %b %Y, %H:%M %Z')
    else:
        stamp='Data: '+meta['data_date']+' (time not recorded)'
    for col,name,hue in parties:
        cmap=palette(hue); fig,ax=plt.subplots(figsize=(17,9.8),dpi=120);fig.subplots_adjust(left=.035,right=.965,top=.98,bottom=.115)
        t.plot(ax=ax,column=col,cmap=cmap,norm=norm,edgecolor='white',linewidth=1.4)
        ax.set_axis_off();ax.set_aspect('equal');ax.margins(.015)
        draw_labels(fig,ax,t,cmap,col)
        cax=fig.add_axes([.29,.065,.42,.018]); cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax,orientation='horizontal',ticks=np.arange(0,61,10),extend='max');cb.ax.set_xticklabels([f'{i}%' if i!=60 else '60%+' for i in range(0,61,10)]);cb.outline.set_visible(False)
        fig.text(.5,.018,stamp,fontsize=9.5,color='#555555',ha='center')
        fig.savefig(O/f'{col}.png',dpi=200,facecolor='white');fig.savefig(O/f'{col}.svg',facecolor='white');plt.close(fig)
if __name__=='__main__': main()
