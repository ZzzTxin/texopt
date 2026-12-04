"""以实际源码和编译证据计数问题类别；保留、修复与未决项分开记录。"""
from __future__ import annotations
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from texopt import perceive as P,actions
from content import CASES
from build_originals import DEFECTS

HERE=Path(__file__).resolve().parent

def source_issues(src,cfg):
    parsed=P.parse_source(src)
    width=P.text_area_mm(parsed)[0]
    actual=(width-7)/2 if cfg['twocol'] else width
    out={key:[] for key,*_ in DEFECTS}
    def add(key,line,detail):out[key].append({'line':line,'detail':detail})
    for target in actions.list_fig_targets(src):
        expr=target['width'] or ''
        mm=P._len_to_mm(expr)
        if mm is not None and mm>actual+0.3:add('absolute_figure',target['line'],f"fig#{target['index']}: {expr} > {actual:.2f}mm实际可用宽度")
        m=re.fullmatch(r'([0-9.]+)\\(?:line|column)width',expr)
        if m and float(m[1])>1:add('relative_figure',target['line'],expr)
    for x in P.oversized_fig_heights(src):add('figure_height',x['line'],x['expr'])
    for x in P.overfull_subfig_rows(src,max_sum=.95):add('subfigure_sum',x['line'],str(x['sum']))
    for x in P.narrow_tables(src,text_w_mm=actual):add('table_narrow',x['line'],str(x['spec']))
    for x in P.title_size_violations(src):add('title_size',x['line'],x['cmd'])
    for x in P.header_arg_violations(src):add('header_abnormal',x['line'],x['arg'])
    p=P.parskip_violation(src)
    if p:add('parskip',p['line'],p['expr'])
    # 明确的行级排版命令；章节字号与正文局部字号分别计数。
    for i,line in enumerate(src.splitlines(),1):
        if line.lstrip().startswith('%'):continue
        if re.search(r'\\(?:sub)?section\{\\(?:Huge|huge|LARGE|Large)',line):add('heading_size',i,line.strip())
        if line.startswith('{') and re.search(r'\\(?:Huge|Large|small)\b',line):add('local_size',i,line[:60])
        if re.search(r'\\vspace\*?\{(?:1[5-9]|2[0-9])mm\}',line):add('manual_vspace',i,line.strip())
        if re.search(r'\\begin\{(?:itemize|enumerate)\}\[',line) and re.search(r'(?:itemsep|topsep|parsep)=(?:1[0-9]|[2-9][0-9])pt',line):add('list_spacing',i,line.strip())
        if line.strip()==r'\newpage':add('manual_pagebreak',i,line.strip())
        if re.fullmatch(r'[A-Za-z]{80,}[0-9]*。?',line.strip()):add('long_identifier',i,line.strip())
        if r'\url{' in line and len(line)>100 and r'\usepackage{xurl}' not in src:add('long_url',i,line.strip())
    for x in actions.list_float_targets(src):
        if x['spec']=='H' or actions._unstable_spec(x['spec']):add('float_placement',x['line'],f"{x['kind']}#{x['index']}[{x['spec']}]")
    return out,actual

def inventory(key):
    run=HERE/'runs'/key;cfg=CASES[key]
    before=json.loads((run/'before.json').read_text(encoding='utf-8'))
    after=json.loads((run/'final.json').read_text(encoding='utf-8'))
    a=(run/'before/main.tex').read_text(encoding='utf-8');b=(run/'after/main.tex').read_text(encoding='utf-8')
    old,width=source_issues(a,cfg);new,_=source_issues(b,cfg)
    # 超宽表格直接以实际编译定位为依据，不能把所有tabular都叫超宽。
    old['table_width']=before['issues'].get('tables_overwide',[])
    new['table_width']=after['issues'].get('tables_overwide',[])
    rows=[]
    for ident,name,loc,action in DEFECTS:
        if not old[ident]:continue
        status='已消除' if not new[ident] else '仍有诊断项'
        rows.append({'id':ident,'name':name,'location':loc,'original_occurrences':len(old[ident]),
          'remaining_occurrences':len(new[ident]),'status':status,'available_action':action,
          'original_evidence':old[ident],'remaining_evidence':new[ident]})
    result={'case':key,'actual_linewidth_mm':round(width,3),'distinct_detected_problem_types':len(rows),
      'types_cleared':sum(x['remaining_occurrences']==0 for x in rows),'rows':rows,
      'counting_rule':'只计实际源码或编译中确认存在的不同问题类；同类多处不重复增加类别。浮动参数消除不等于图文关系全部最优，视觉结论另存。'}
    assert result['distinct_detected_problem_types']>=6,result
    (run/'issue_inventory.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result

if __name__=='__main__':
    for key in CASES:
        r=inventory(key);print(json.dumps({k:r[k] for k in ['case','distinct_detected_problem_types','types_cleared']},ensure_ascii=False))
