from artifact_tool import Workbook, SpreadsheetFile
from pathlib import Path
w=Workbook.create()
header={"fill":"#17384B","font":{"bold":True,"color":"#FFFFFF"},"row_height":25}
for name,rows,widths in [
 ('Planning', [['depth_m','A','B'],[100,0,0],[150,20,20],[200,40,48],[250,60,68]],[18,22,22]),
 ('RepeatReview',[['depth_m','profile_ms','reading_ms','protected'],[100,0,0,1],[100,0,0,1],[150,20,19,0],[150,20,21,0],[200,40,37,0],[200,40,43,0],[250,60,60,1],[250,60,60,1]],[18,20,20,18]),
 ('Instructions',[['Field / step','Instructions'],['Example data','All values are synthetic and for teaching only.'],['Planning','One row per increasing station. First header depth_m; subsequent headers are unique named passes (1–6).'],['Planning times','Integrated one-way travel time in milliseconds, strictly increasing within each pass.'],['Planning anchor','After importing select the observed anchor and withheld target, enter observed anchor time and acknowledge assumptions.'],['RepeatReview','One row per individual reading. Duplicate depths are expected. Profile and protected flag must agree within each depth.'],['RepeatReview profile_ms','Integrated one-way travel time for one named pass; compare other passes in separate runs.'],['RepeatReview protected','0 or 1; 1 means station must remain in every protected review.'],['Reading allowance','Set a nonnegative E (ms) and slowness fraction delta (0 <= delta < 1) in the app.'],['Excel import','Save as .xlsx, no formulas or missing cells. Edit only the intended sheet; do not change the header names.'],['Scope','Conditional finite-model research tool; not calibrated field uncertainty or automatic correction.']],[25,95])]:
 s=w.worksheets.add(name);s.get_range_by_indexes(0,0,len(rows),len(rows[0])).values=rows
 s.get_range_by_indexes(0,0,1,len(rows[0])).format=header
 s.freeze_panes.freeze_rows(1)
 for j,width in enumerate(widths):s.get_range_by_indexes(0,j,len(rows),1).format.column_width=width
 if name=='Instructions':
  s.get_range('B2:B11').format.wrap_text=True;s.get_range('A2:B11').format.row_height=42
 else:
  s.get_range_by_indexes(1,0,len(rows)-1,len(rows[0])).format.fill='#EAF4F4'
  s.get_range_by_indexes(1,0,len(rows)-1,len(rows[0])).set_number_format('0.###############')
SpreadsheetFile.export_xlsx(w).save(str(Path(__file__).resolve().parent.parent / 'earthQ_Example.xlsx'))
