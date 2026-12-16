import csv,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
r=list(csv.DictReader(open(Path(sys.argv[1])/'case_critical_radii.csv')))
plt.rcParams.update({'font.size':10,'pdf.fonttype':42,'ps.fonttype':42})
fig,ax=plt.subplots(figsize=(7,3.2),layout='constrained')
for key,label,ls in [('critical_no_loss_m','No lost station','-'),('critical_one_loss_m','Any one planned station lost','--')]:
 v=np.array([float(a[key]) for a in r]);xs=np.r_[0,np.unique(v),max(v)+1];ys=np.array([np.count_nonzero(v>=x) for x in xs]);line,=ax.step(xs,ys,where='pre',label=label,linestyle=ls,linewidth=1.9);ax.scatter([25],[np.count_nonzero(v>=25)],color=line.get_color(),s=28,zorder=4)
ax.axvline(25,color='0.55',lw=.8,ls=':');ax.annotate('637',xy=(25,637),xytext=(18,565),arrowprops={'arrowstyle':'-','color':'.4'},va='center');ax.annotate('358',xy=(25,358),xytext=(29,405),arrowprops={'arrowstyle':'-','color':'.4'},va='center')
ax.set(xlim=(0,90),ylim=(0,665),xlabel='Allowed absolute placement displacement (m)',ylabel='Feasible well–mask settings (of 638)');ax.xaxis.set_major_locator(MultipleLocator(10));ax.legend(loc='upper right',frameon=False);ax.grid(axis='y',alpha=.22);fig.savefig(sys.argv[2]);plt.close(fig)
