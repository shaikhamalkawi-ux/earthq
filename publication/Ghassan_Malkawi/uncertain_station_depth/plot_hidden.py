import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
matplotlib.rcParams['pdf.fonttype']=42
from matplotlib.ticker import FixedLocator
import sys
p,output=map(Path,sys.argv[1:]);rows=list(csv.DictReader(p.open()));ds=[0,.25,.5,1,2,5,10,25]
fig,axs=plt.subplots(1,2,figsize=(9.3,3.25),sharey=True)
for r,ax,title in [(1,axs[0],'A  No loss'),(2,axs[1],'B  One lost label')]:
 s={float(x['d_m']):x for x in rows if int(x['r'])==r}
 for field,label,ls,marker,c in [('revealed_frozen_pass','Revealed: frozen plan','-','o','#296D9B'),('hidden_frozen_pass','Hidden: same plan','--','s','#9A5A22'),('hidden_optimal_pass','Hidden: matched-count optimum',':','^','#287F68'),('hidden_full_feasible','Hidden: full catalogue','-.','D','#666666')]:
  ax.plot(range(len(ds)),[int(s[d][field]) for d in ds],label=label,linestyle=ls,marker=marker,markersize=4.5,linewidth=1.6,color=c)
 ax.set_xticks(range(len(ds)),[str(d) for d in ds]);ax.set_xlabel('Placement halfwidth (m; discrete settings)');ax.set_title(title,loc='left',fontsize=10,fontweight='bold');ax.grid(axis='y',alpha=.25);ax.set_ylim(-12,660);ax.set_xlim(-.25,7.25)
axs[0].set_ylabel('Feasible settings (of 638)');handles,labels=axs[0].get_legend_handles_labels();fig.legend(handles,labels,ncol=2,loc='lower center',bbox_to_anchor=(.5,-.02),frameon=False,fontsize=9);fig.subplots_adjust(left=.09,right=.985,bottom=.25,top=.88,wspace=.12);fig.savefig(output,bbox_inches='tight',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
