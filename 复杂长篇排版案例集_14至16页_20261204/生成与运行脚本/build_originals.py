"""十四至十六页复杂合成稿；容量试排与正式冻结严格分开。"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import sys
import fitz
from content import CASES,paragraphs
from asset_helpers import asset,table as core_table,listing as core_list,FONT,BLUE,ORANGE,GREEN

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'复杂长篇排版案例集_14至16页_20261204'
sys.path.insert(0,str(ROOT))
from texopt import engine,actions,perceive as P,score as S
from texopt.requirements import Requirement

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')

def portrait(path,cfg):
    doc=fitz.open();p=doc.new_page(width=420,height=700);p.insert_font(fontname='zh',fontfile=FONT)
    p.insert_text((20,30),cfg['short']+'｜恢复协议',fontname='zh',fontsize=16,color=BLUE)
    for i,label in enumerate(['冻结输入与配置','验证当前检查点','定位未完成阶段','执行可重复步骤','核对产物清单','发布新版本摘要']):
        y=65+i*90;p.draw_rect(fitz.Rect(75,y,345,y+52),fill=(.90,.95,.99),color=BLUE,width=1.5)
        p.insert_text((98,y+32),label,fontname='zh',fontsize=18,color=BLUE)
        if i<5:p.draw_line((210,y+55),(210,y+85),color=BLUE,width=2)
    p.insert_text((24,650),'遇到缺少材料或决定时，保留当前状态。',fontname='zh',fontsize=14)
    p.insert_text((24,678),'人工构造协议图；前后稿使用同一原图文件。',fontname='zh',fontsize=12)
    doc.subset_fonts();doc.save(path,garbage=4,deflate=True);doc.close()

def new_chart(path,cfg,kind):
    doc=fitz.open();p=doc.new_page(width=600,height=330);p.insert_font(fontname='zh',fontfile=FONT)
    names=['关闭前事件分布','关闭后修订分布','依赖与重放阶段','扰动条件比较','队列预算与检查点']
    p.insert_text((18,27),cfg['short']+'｜'+names[kind],fontname='zh',fontsize=16,color=BLUE)
    if kind==2:
        for i,label in enumerate(['原始事件','身份核对','窗口固定','版本发布']):
            x=20+i*145;p.draw_rect(fitz.Rect(x,100,x+125,167),color=BLUE,fill=(.9,.95,.98))
            p.insert_text((x+12,139),label,fontname='zh',fontsize=16,color=BLUE)
            if i<3:p.draw_line((x+127,135),(x+142,135),color=BLUE,width=2)
        p.insert_text((30,230),'连线表示显式处理依赖，不表示自动发现的因果关系。',fontname='zh',fontsize=14)
        p.insert_text((30,260),'每次重放固定输入清单、逻辑时间与策略版本。',fontname='zh',fontsize=14)
    else:
        p.draw_line((55,259),(568,259),color=BLUE);p.draw_line((55,62),(55,259),color=BLUE)
        for j,color in enumerate([BLUE,ORANGE,GREEN]):
            vals=[24+kind*3+j*7+((i*9+j*4)%39) for i in range(6)]
            pts=[(75+i*91,259-v*2.1) for i,v in enumerate(vals)]
            for a,b in zip(pts,pts[1:]):p.draw_line(a,b,color=color,width=2)
            for pt in pts:p.draw_circle(pt,3,color=color,fill=color)
            p.insert_text((325+j*80,51),'条件'+chr(65+j),fontname='zh',fontsize=11,color=color)
        for i in range(6):p.insert_text((65+i*91,281),'档位'+str(i+1),fontname='zh',fontsize=11)
        for i in range(5):p.insert_text((20,261-i*42),str(i*20),fontname='zh',fontsize=10)
    p.insert_text((18,315),'固定构造数值；不代表真实监测、设备运行或实验性能。',fontname='zh',fontsize=11)
    doc.subset_fonts();doc.save(path,garbage=4,deflate=True);doc.close()

CAPTIONS=[
 '登记、检查、窗口固定与汇总的处理关系。原图内容和连接顺序冻结。',
 '六个窗口的固定示例值。三条曲线对应演示配置，不表示真实方法性能。',
 '八个窗口的合成状态矩阵。行是检查状态，列是固定窗口，数值不随排版变化。',
 '四类检查路径的构造记录数。条形图用于核对路径，不估计现实异常比例。',
 '输入、配置、阶段记录与正式产物的归档关系。各清单指向同一运行版本。',
 '异常恢复协议的六个步骤。纵向流程的文字、顺序与箭头在两份稿件中保持一致。',
 '同一批事件在关闭前和关闭后形成的两组记录。两幅图均为合成内容，子图标签不变。',
 '事件身份核对与窗口版本之间的重放依赖。连线只表示显式协议关系。',
 '四类扰动中的离散档位示例。连接线只帮助阅读，不说明中间档位经过实测。',
 '三组配置的构造队列预算。各点用于说明记录口径，不作为生产资源配置建议。',
]

def figure(cfg,n):
    specs=['H','h!','H','h','H','H','h!','H','h!','H']
    lines=[r'\begin{figure}['+specs[n-1]+']',r'\centering']
    if n==6:lines+=[r'\includegraphics[height=0.47\textheight,keepaspectratio]{figs/figure6.pdf}']
    elif n==7:
        lines += [r'\mbox{%',r'\begin{subfigure}{0.56\linewidth}',r'\includegraphics[width=\linewidth]{figs/pair_a.pdf}',r'\caption{关闭前的固定样例}',r'\end{subfigure}',r'\hspace{0.01\linewidth}',r'\begin{subfigure}{0.55\linewidth}',r'\includegraphics[width=\linewidth]{figs/pair_b.pdf}',r'\caption{关闭后的修订样例}',r'\end{subfigure}}']
    else:
        width=(str(145+n%4)+'mm') if not cfg['twocol'] else str(104+(n*3)%9)+'mm'
        if n==3:width=r'1.12\linewidth'
        lines += [r'\includegraphics[width='+width+']{figs/figure'+str(n)+'.pdf}']
    lines += [r'\caption{'+CAPTIONS[n-1]+'}',r'\label{fig:f'+str(n)+'}',r'\end{figure}','']
    return '\n'.join(lines)

def added_table(cfg,n):
    if n==4:
        col='24mm' if not cfg['twocol'] else '12mm'
        lines=[r'\begin{table}[H]',r'\centering',r'\caption{冲突决定的状态映射。此表故意设置过窄固定列宽。}',r'\label{tab:t4}',r'\begin{tabular}{p{'+col+'}p{'+col+'}}',r'\toprule',r'原状态 & 后续状态 \\',r'\midrule',r'材料缺席 & 等待补齐 \\',r'身份冲突 & 人工复核 \\',r'时间修订 & 新建版本 \\',r'重复凭据 & 核对副本 \\',r'\bottomrule',r'\end{tabular}',r'\end{table}','']
        return '\n'.join(lines)
    if n==5:
        cap='扰动配置与预期检查范围。四种因素采用固定离散档位。'
        rows=[('等待阈值变化时核对迟到记录的版本归属与有效数量','4','3'),('输入缺失变化时同时保留缺席状态和计算有效集合','5','2'),('重试顺序变化时核对文件清单、重复凭据和正式版本','3','1'),('窗口粒度变化时重新检查边界记录与跨窗口关联','4','2')]
    else:
        cap='资源边界与恢复入口。构造数值只用于验证表格内容保持。'
        rows=[('临时空间达到上限后暂停新任务并保留已完成检查点','32','6'),('待处理队列达到容量后把背压信号传递到输入阶段','48','8'),('缓存版本不一致时拒绝复用并重新计算正式产物','24','4'),('并发工作目录隔离时核对各自产物清单与来源编号','16','3')]
    return '\n'.join([r'\begin{table}[h!]',r'\centering',r'\caption{'+cap+'}',r'\label{tab:t'+str(n)+'}',r'\begin{tabular}{lrr}',r'\toprule',r'检查条件 & 构造数 & 待复核 \\',r'\midrule']+[a+' & '+b+' & '+c+r' \\' for a,b,c in rows]+[r'\bottomrule',r'\end{tabular}',r'\end{table}',''])

def nested_list():
    return r'''\begin{enumerate}[itemsep=14pt,topsep=14pt,parsep=10pt]
\item 固定输入与配置，并为本轮所有阶段创建独立工作位置。
\begin{itemize}[itemsep=12pt,topsep=12pt]
\item 输入摘要、策略编号与执行版本必须同时匹配。
\item 未完成阶段保留失败原因，不生成默认成功状态。
\end{itemize}
\item 对成员清单、状态转换与正式产物分别执行核对。
\item 遇到材料或决定缺失时，保存当前状态并等待复核。
\end{enumerate}
'''

def identifier(cfg,n):
    # 长而可分段的编号；采用默认12字符断词即可排入真实栏宽，避免依赖特制分支。
    token='Synthetic'+cfg['link'].replace('-','').title()+'CheckpointMembershipArchiveVersionConfigurationIdentifier'+str(n)
    return '以下为本节冻结的示例凭据，全部字符与顺序需要保留：\n\n'+token+'。\n\n'

def manuscript(cfg):
    options='UTF8,a4paper,fontset=windows,10pt'+(',twocolumn' if cfg['twocol'] else '')
    s=r'\documentclass['+options+r']{ctexart}'+'\n'+r'\usepackage[margin='+str(cfg['margin'])+r'mm,top=25.4mm,bottom=25.4mm]{geometry}'+'\n'
    s+=r'''\usepackage{graphicx,float,booktabs,amsmath,amssymb,enumitem,array,subcaption,fancyhdr}
\usepackage[hidelinks]{hyperref}
\setlength{\columnsep}{7mm}
\setlength{\parskip}{9pt}
\setlength{\headheight}{16pt}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{本稿用于完整展示合成输入登记检查窗口汇总异常恢复多源冲突事件重放资源预算版本迁移人工复核与长期归档的全部说明并保留每项追溯凭据}
\fancyfoot[C]{\thepage}
'''
    s+=r'\title{\Huge '+cfg['title']+'}\n'+r'''\author{texopt 复杂长篇合成案例}
\date{}
\begin{document}
\maketitle
\begin{abstract}
本报告为人工构造的复杂排版演示，所有正文、数据和图表均为合成内容，不是真实发表论文或实测结果。
报告包含多源关联、异常恢复、版本追溯、资源预算与人工复核等完整说明，形成跨页、跨对象的阅读结构。
原稿形成后冻结内容，后续仅通过白名单排版动作修改间距、字号、图表尺寸和浮动参数，保持文字、公式、引用与图表内容。
\end{abstract}
\noindent\textbf{关键词：}合成事件；协同核验；恢复协议；状态追溯；可重复执行

'''
    for i,title in enumerate(cfg['sections']):
        s+=r'\section{'+(r'\Huge ' if i in (2,7,10) else '')+title+'}\n'
        ps=paragraphs(cfg,i)
        for j,p in enumerate(ps):
            if (i,j) in [(1,2),(5,3),(8,2),(11,3)]:s+='{'+r'\Large '+p+'}\n\n'
            elif (i,j)==(9,3):s+='{'+r'\small '+p+'}\n\n'
            else:s+=p+'\n\n'
            if (i,j)==(0,2):
                # 在任何图表之前，连续普通正文之间的单处误分页，白名单可独立验证。
                s+='% 人工注入：本节连续论述之间误插分页，无章节/图表边界用途。\n'+r'\newpage'+'\n\n'
            if (i,j)==(0,4):s+=figure(cfg,1)
            if (i,j)==(1,1):s+=core_table(cfg,0)
            if (i,j)==(1,3):s+=core_list(0)
            if (i,j)==(2,2):s+=r'\vspace{15mm}'+'\n\n'
            if (i,j)==(2,4):s+=figure(cfg,2)
            if (i,j)==(3,1):
                s+=r'''有效成员集合为$V_w$，其中每个成员已通过指定字段检查。示例均值和偏差分别定义为
\begin{equation}
\mu_w=\frac{1}{|V_w|}\sum_{i\in V_w}x_i,\quad |V_w|>0.
\label{eq:mean}
\end{equation}
\begin{equation}
d_w=\frac{1}{|V_w|}\sum_{i\in V_w}|x_i-\mu_w|.
\label{eq:deviation}
\end{equation}
集合为空时只记录状态，不使用零值代替。两式仅定义构造样例的计算口径。

'''
            if (i,j)==(3,3):s+=core_list(1)
            if (i,j)==(4,1):s+=core_table(cfg,1)
            if (i,j)==(4,4):s+=figure(cfg,3)
            if (i,j)==(5,1):s+=core_table(cfg,2)
            if (i,j)==(5,3):s+=r'\vspace{17mm}'+'\n\n'
            if (i,j)==(5,4):s+=figure(cfg,4)+figure(cfg,6)
            if (i,j)==(6,1):s+=figure(cfg,5)
            if (i,j)==(6,3):
                s+=identifier(cfg,1)+'示例归档地址如下：\n\n'+r'\url{https://example.org/synthetic/'+cfg['link']+'/archive/configuration/abcdefghijklmnopqrstuvwxyz0123456789abcdefghijklmnopqrstuvwxyz0123456789abcdefghijklmnopqrstuvwxyz0123456789}'+'\n\n'+core_list(2)
            if (i,j)==(7,1):s+=added_table(cfg,4)
            if (i,j)==(7,4):s+=figure(cfg,7)
            if (i,j)==(8,1):
                s+=r'\subsection{\Large 逻辑时间与关闭边界}'+'\n'
                s+=r'''窗口索引使用固定逻辑起点$t_0$和步长$\Delta$，事件时间$t_i$对应
\begin{equation}
k_i=\left\lfloor\frac{t_i-t_0}{\Delta}\right\rfloor,\quad \Delta>0.
\label{eq:window}
\end{equation}
在关闭时刻$c_w$判断是否进入修订队列，保留关系为
\begin{equation}
q_i=\begin{cases}0,&a_i<c_w,\\1,&a_i\ge c_w.\end{cases}
\label{eq:revision}
\end{equation}
这里$a_i$是接收时间，$q_i$只表示当前版本与修订队列的归属。

'''
            if (i,j)==(8,4):s+=figure(cfg,8)
            if (i,j)==(9,1):s+=added_table(cfg,5)
            if (i,j)==(9,4):s+=figure(cfg,9)
            if (i,j)==(10,1):s+=added_table(cfg,6)
            if (i,j)==(10,2):s+=nested_list()
            if (i,j)==(10,4):s+=figure(cfg,10)
            if (i,j)==(11,1):s+=r'\vspace{16mm}'+'\n\n'
            if (i,j)==(11,4):s+=identifier(cfg,2)
            if (i,j)==(12,1):s+=r'\subsection{\Large 材料交接与复核条件}'+'\n'+nested_list()
        if i==4:s+=r'处理关系见图\ref{fig:f1}，窗口曲线见图\ref{fig:f2}，矩阵见图\ref{fig:f3}；表\ref{tab:t2}与式\eqref{eq:mean}、式\eqref{eq:deviation}使用相同口径。'+'\n\n'
        if i==8:s+=r'并排样例见图\ref{fig:f7}，重放关系见图\ref{fig:f8}；式\eqref{eq:window}与式\eqref{eq:revision}的边界约定保持固定。'+'\n\n'
        if i==12:s+=r'异常路径与恢复步骤分别见图\ref{fig:f4}、图\ref{fig:f6}，归档关系见图\ref{fig:f5}，扰动与预算见图\ref{fig:f9}、图\ref{fig:f10}及表\ref{tab:t5}、表\ref{tab:t6}。'+'\n\n'
    return s+r'\end{document}'+'\n'

def pilot(key,cfg):
    folder=HERE/'pilots'/key;(folder/'figs').mkdir(parents=True,exist_ok=True)
    for n in range(1,6):
        p=folder/'figs'/f'figure{n}.pdf'
        if not p.exists():asset(p,cfg,n-1)
    if not (folder/'figs/figure6.pdf').exists():portrait(folder/'figs/figure6.pdf',cfg)
    for name,kind in [('pair_a.pdf',0),('pair_b.pdf',1),('figure8.pdf',2),('figure9.pdf',3),('figure10.pdf',4)]:
        if not (folder/'figs'/name).exists():new_chart(folder/'figs'/name,cfg,kind)
    src=manuscript(cfg);(folder/'main.tex').write_text(src,encoding='utf-8')
    r=engine.compile_tex(str(folder/'main.tex'),passes=2,timeout=100)
    if not r.ok:raise RuntimeError(str(r.first_error)+'\n'+r.log[-1800:])
    with fitz.open(folder/'main.pdf') as d:before=len(d)
    estimate=src
    for fn in [actions.inject_quality_macros,actions.remove_manual_pagebreak,actions.normalize_title,actions.normalize_heading_size,
               actions.normalize_local_font_size,actions.remove_excessive_vspace,actions.reduce_list_spacing,
               actions.normalize_parskip,actions.normalize_header,actions.break_long_urls,actions.fix_table_width,
               actions.reduce_oversized_figures,actions.balance_pages]:
        val=fn(estimate)
        if val[1]:estimate=val[0]
    val=actions.add_hyphenation_points(estimate)
    if val[1]:estimate=val[0]
    val=actions.sanitize_float_specs(estimate,'tbp',True)
    if val[1]:estimate=val[0]
    # 估计模型定点修正绝对宽度之后的内容容量，不作为正式输出。
    for n in [1,2,3,4,5,9,10,11]:
        val=actions.set_fig_width(estimate,r'\linewidth',n)
        if val[1]:estimate=val[0]
    (folder/'capacity.tex').write_text(estimate,encoding='utf-8')
    r=engine.compile_tex(str(folder/'capacity.tex'),passes=2,timeout=100)
    if not r.ok:raise RuntimeError(str(r.first_error)+'\n'+r.log[-1800:])
    with fitz.open(folder/'capacity.pdf') as d:after=len(d)
    hygiene=P.parse_source(src)
    info={'case':key,'draft_only':True,'original_pages':before,'capacity_pages':after,'characters':len(src),
          'core_paragraphs':cfg['core_paragraphs'],'extra_paragraphs':cfg['extra_paragraphs'],
          'semantic_estimate_preserved':S.semantic_diff(src,estimate,Requirement(content_hard=True))['preserved'],
          'source_sha256':sha(folder/'main.tex')}
    write(folder/'capacity_check.json',info);print(json.dumps(info,ensure_ascii=False),flush=True)

DEFECTS=[
 ('absolute_figure','绝对图宽超过真实栏宽或版心','源码标签fig:f1、f2、f4、f5、f8、f9、f10','set_fig_width'),
 ('relative_figure','相对图宽大于一栏','图3：1.12\\linewidth','normalize_fig_width'),
 ('figure_height','纵向流程图高度过大','恢复协议图（源码fig:f6）：0.47\\textheight','reduce_oversized_figures'),
 ('subfigure_sum','并排子图总宽超栏','图7：0.56+0.55倍栏宽','reduce_oversized_figures'),
 ('table_width','长说明列造成表格过宽','表1、2、3、5、6','fix_table_width'),
 ('table_narrow','固定列过窄导致表格失衡','表4','fix_table_width'),
 ('title_size','文档标题字号过大','首页标题','normalize_title'),
 ('heading_size','章节及小节标题字号超限','第3、8、11节及两处小节','normalize_heading_size'),
 ('local_size','正文局部字号不统一','第2、6、9、10、12节','normalize_local_font_size'),
 ('manual_vspace','连续正文中的过大垂直间距','第3、6、12节','remove_excessive_vspace'),
 ('list_spacing','普通及嵌套列表间距过大','第2、4、7、11、13节','reduce_list_spacing'),
 ('manual_pagebreak','普通连续正文中的误分页','第1节图表之前','remove_manual_pagebreak'),
 ('long_identifier','长英文凭据不可断行','第7、12节','add_hyphenation_points'),
 ('long_url','长URL的连续字符溢出','第7节','break_long_urls'),
 ('header_abnormal','长页眉挤占或越过版心','第2页开始的页眉','normalize_header'),
 ('float_placement','H强排与不稳定浮动参数','十张图与六张表，部分连续排列','sanitize_float_specs / set_float_spec'),
 ('parskip','全局段距偏大','导言区9pt段距','normalize_parskip'),
]

def freeze(key,cfg):
    dest=OUT/key;src=dest/'原始源码';pilot=HERE/'pilots'/key
    if src.exists():raise FileExistsError('不覆盖冻结原稿：'+str(src))
    d=json.loads((pilot/'capacity_check.json').read_text(encoding='utf-8'))
    assert 14<=d['original_pages']<=16 and 14<=d['capacity_pages']<=16,d
    assert d['source_sha256']==sha(pilot/'main.tex') and (pilot/'main.tex').read_text(encoding='utf-8')==manuscript(cfg)
    assert d['semantic_estimate_preserved'],d
    (src/'figs').mkdir(parents=True)
    shutil.copy2(pilot/'main.tex',src/'main.tex')
    for p in (pilot/'figs').glob('*.pdf'):shutil.copy2(p,src/'figs'/p.name)
    write(dest/'合成来源与原稿清单.json',{'synthetic':True,'date':'2026-12-04','title':cfg['title'],
      'generator':'workbench/complex_showcase_20261204/build_originals.py','frozen_original_hashes':{p.relative_to(src).as_posix():sha(p) for p in src.rglob('*') if p.is_file()},
      'deliberate_layout_defects':[dict(id=a,name=b,location=c,available_action=e) for a,b,c,e in DEFECTS],
      'object_counts':{'sections':14,'subsections':2,'figures':10,'image_files':11,'tables':6,'display_equations':4},
      'generation_capacity_check':d,'content_policy':'合成内容生成后冻结；正文、公式、交叉引用、图表内容不改，优化仅发生在workbench副本。'})
    print('FROZEN '+key,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['pilot','freeze']);ap.add_argument('key',nargs='?',default='all');ap.add_argument('--jobs',type=int,default=1);a=ap.parse_args()
    selected=[(k,c) for k,c in CASES.items() if a.key in ('all',k)]
    with ThreadPoolExecutor(max_workers=min(a.jobs,3)) as pool:
        futures=[pool.submit(pilot if a.mode=='pilot' else freeze,k,c) for k,c in selected]
        for f in futures:f.result()
