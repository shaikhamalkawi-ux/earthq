"""New eligibility audit from documented historical A4R8 Appendix B.1.
Does not claim recovery of the historic split order or fit/calibration arrays.
"""
import collections,hashlib,json,math,sys
from pathlib import Path
import openpyxl
p=Path(sys.argv[1]);out=Path(sys.argv[2]);assert hashlib.sha256(p.read_bytes()).hexdigest()=='932be378481ecf1dabb157b1c18577d0caa192d26a6f761e855daa11b4ce4ce7'
w=openpyxl.load_workbook(p,read_only=True,data_only=True);s=w['Checkshots_SA_OpenFile_new'];rows=iter(s.values);header=next(rows);cols={h:i for i,h in enumerate(header)};groups=collections.defaultdict(list);wells=set();n=0
for row in rows:
    n+=1;well=row[cols['Well_ID']];sid=row[cols['VS_ID']];wells.add(well);groups[(well,sid)].append((row[cols['Deviation']],row[cols['Depth_relative_to_Datum_TVD_m']],row[cols['One_Way_Time_from_Datum_ms']]))
assert all(len({r[0] for r in rs})==1 for rs in groups.values())
counts=collections.Counter();valid=collections.defaultdict(list);allvertical=set();reasons=collections.Counter();duplicate_pairs=0;invalid_rows=0
for (well,sid),rs in groups.items():
    if str(rs[0][0]).strip().lower()!='vertical':counts['nonvertical']+=1;continue
    allvertical.add(well);counts['vertical']+=1
    pairs=[(z,t) for _,z,t in rs if isinstance(z,(float,int)) and isinstance(t,(float,int)) and math.isfinite(z) and math.isfinite(t)]
    invalid_rows+=len(rs)-len(pairs);duplicate_pairs+=len(pairs)-len(set(pairs));pairs=sorted(set(pairs));
    if len({z for z,t in pairs})!=len(pairs):reasons['same_depth_conflict']+=1;continue
    if any(t1>=t2 for (_,t1),(_,t2) in zip(pairs,pairs[1:])):reasons['nonincreasing_time']+=1;continue
    if len(pairs)<7:reasons['fewer_than_7']+=1;continue
    valid[well].append((len(pairs),sid));counts['eligible_surveys']+=1
selected={str(k):sorted(v,key=lambda t:(-t[0],str(t[1])))[0] for k,v in valid.items()}
record={'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'rows':n,'well_ids':len(wells),'surveys':len(groups),'survey_counts':dict(counts),'vertical_well_ids':len(allvertical),'no_vertical_well_ids':len(wells-allvertical),'vertical_without_eligible_survey_well_ids':len(allvertical-set(valid)),'eligible_well_ids':len(valid),'extra_eligible_surveys':counts['eligible_surveys']-len(valid),'vertical_rejection_reasons_first_applicable':dict(reasons),'exact_duplicate_vertical_pairs_removed':duplicate_pairs,'invalid_vertical_rows_ignored':invalid_rows,'scope':'Independent documented eligibility-rule replay, not authenticated historical split membership or full calibration. Group key (Well_ID, VS_ID); first reason same depth, nonincreasing then count.'}
out.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
