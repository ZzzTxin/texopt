"""制作长篇合成原稿。pilot 可调整内容容量，freeze 后拒绝覆盖原稿。"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

import fitz
from content import CASES, paragraphs

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / '长篇综合排版案例集_20261204'
sys.path.insert(0, str(ROOT))
from texopt import engine, actions

FONT = 'C:/Windows/Fonts/msyh.ttc'
BLUE = (.13, .34, .57)
ORANGE = (.86, .42, .16)
GREEN = (.13, .55, .44)

def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def asset(path, cfg, kind):
    doc = fitz.open(); p = doc.new_page(width=600, height=250)
    p.insert_font(fontname='zh', fontfile=FONT)
    def txt(x, y, s, size=12, color=BLUE):
        p.insert_text((x,y), s, fontname='zh', fontsize=size, color=color)
    txt(18, 25, cfg['short']+'｜'+['处理阶段','窗口示例值','状态分布','异常核对','归档结构'][kind],16)
    if kind in (0,4):
        labels = ['输入登记','字段检查','窗口固定','汇总输出'] if kind == 0 else ['输入清单','运行配置','阶段记录','产物清单']
        for i,label in enumerate(labels):
            x=20+i*145
            p.draw_rect(fitz.Rect(x,75,x+125,140),color=BLUE,fill=(.91,.95,.99),width=1.4)
            txt(x+14,112,label,15)
            if i<3:
                p.draw_line((x+127,108),(x+140,108),color=BLUE,width=2)
        txt(25,180,'每个阶段保留输入范围、检查状态与输出位置。',13)
        txt(25,205,'失败记录单独归档；原始输入不被中间计算覆盖。',13)
    elif kind==1:
        p.draw_line((55,195),(565,195),color=BLUE)
        p.draw_line((55,52),(55,195),color=BLUE)
        for j,(vals,color) in enumerate(zip([[35,49,56,62,75,83],[29,35,48,57,62,70],[22,32,40,46,57,65]],[BLUE,ORANGE,GREEN])):
            pts=[(75+i*91,195-v*1.4) for i,v in enumerate(vals)]
            for a,b in zip(pts,pts[1:]):p.draw_line(a,b,color=color,width=2.2)
            for pt in pts:p.draw_circle(pt,3,color=color,fill=color)
            txt(335+j*77,49,'配置'+chr(65+j),11,color)
        for i in range(6):txt(68+i*91,215,'W'+str(i+1),11)
        for i,v in enumerate([0,25,50,75]):txt(20,198-i*35,str(v),10)
    elif kind==2:
        for j,label in enumerate(['正常','待复核','重复','迟到']):
            txt(18,79+j*35,label,12)
            for i in range(8):
                v=((i*3+j*5+kind)%9)/10
                fill=(.92-.55*v,.96-.45*v,.99-.30*v)
                p.draw_rect(fitz.Rect(95+i*59,57+j*35,148+i*59,87+j*35),color=(1,1,1),fill=fill)
                txt(110+i*59,77+j*35,str((i*3+j*5+kind)%9),11)
        for i in range(8):txt(106+i*59,217,'W'+str(i+1),10)
    else:
        for i,(label,val,color) in enumerate(zip(['完整路径','字段缺失','重复记录','迟到修订'],[24,18,12,8],[BLUE,GREEN,ORANGE,(.5,.45,.7)])):
            y=65+i*37;txt(20,y+16,label,12)
            p.draw_rect(fitz.Rect(120,y,120+val*15,y+24),fill=color,color=color)
            txt(130+val*15,y+17,str(val),12)
    txt(18,240,'合成示意图与固定演示数值，不代表真实观测或方法性能。',10,(.35,.35,.35))
    doc.subset_fonts();doc.save(path,garbage=4,deflate=True);doc.close()

def figure(cfg, i):
    # 故意使用小于默认150mm阈值、却超过实际版心/栏宽的绝对宽度。
    widths = [149,147,145,148,146] if not cfg['twocol'] else [110,104,112,106,108]
    specs = ['H','h!','H','h','H']
    captions = [
        '登记、检查、窗口固定与汇总之间的处理关系。各阶段的内容与连接顺序在排版前后保持一致。',
        '六个窗口的固定示例值。三条曲线分别对应演示配置A、B、C，不能解释为真实方法性能。',
        '八个窗口的合成状态分布。行表示状态类型，列表示窗口，数字仅用于复核显示内容。',
        '四类检查路径的构造记录数。条形图用于对照异常路径，不用于估计实际异常发生率。',
        '运行归档的四类清单。输入、配置、阶段记录与正式产物分别保存，以便追溯同一版本。',
    ]
    return '\n'.join([r'\begin{figure}['+specs[i]+']',r'\centering',
        r'\includegraphics[width='+str(widths[i])+r'mm]{figs/figure'+str(i+1)+'.pdf}',
        r'\caption{'+captions[i]+'}',r'\label{fig:f'+str(i+1)+'}',r'\end{figure}',''])

def table(cfg, i):
    if i==0:
        cap='输入字段与检查范围。单元格描述不能在修复时删节。'
        rows=[('来源编号与登记清单中有效来源的一致性核对','24','0'),('事件时间、接收时间与本地排序凭据的联合检查','24','2'),('有效数值与明确缺失状态的区分及原值保留','22','2'),('重复条目与正常相同读数的记录级判别','24','1')]
        headers='检查内容 & 登记数 & 待复核'
    elif i==1:
        cap='构造的窗口核对记录。有效数与待复核数均保留原始口径。'
        rows=[('窗口W1：完整输入与字段检查通过的基础路径','24','0'),('窗口W2：含缺失字段但保留原始记录的复核路径','22','2'),('窗口W3：重复记录单列与有效集合数量守恒检查','23','1'),('窗口W4：关闭后迟到记录形成独立修订版本','20','4'),('窗口W5：无有效成员时输出明确空集合状态','0','0')]
        headers='窗口与说明 & 有效数 & 待复核'
    else:
        cap='异常恢复的执行条件。完整描述在两份稿件中逐字保持。'
        rows=[('读取暂时失败：保存已登记文件清单后重复执行','3','1'),('来源身份冲突：停止自动推进并保留两条凭据','2','2'),('输出发布中断：核对清单后重新生成正式产物','4','0'),('配置版本变化：新建运行而不拼接旧中间结果','5','0')]
        headers='失败与恢复条件 & 样例数 & 待决定'
    lines=[r'\begin{table}[h!]',r'\centering',r'\caption{'+cap+'}',r'\label{tab:t'+str(i+1)+'}',
           r'\begin{tabular}{lrr}',r'\toprule',headers+r' \\',r'\midrule']
    lines += [f'{a} & {b} & {c}'+r' \\' for a,b,c in rows]
    lines += [r'\bottomrule',r'\end{tabular}',r'\end{table}','']
    return '\n'.join(lines)

def listing(i):
    items=[
        ['保留原始输入：状态标记与原值分开，异常不能隐式改成正常。','核对数量守恒：登记、有效、重复与待复核数量需要对应。','固定读取顺序：先形成输入清单，再按编号执行字段检查。'],
        ['窗口成员固定后才计算示例统计量，空集合不以数字零代替。','每个输出记录参与计算的输入编号，图表只展示同一版本的结果。','发生失败时保留已有检查点，同时记录后续重新执行的条件。'],
        ['清单摘要用于定位变化，最终内容核对仍可回到完整记录。','长编号和链接允许换行，字符顺序及路径不允许被删改。','正式归档保留原始输入、当前配置、阶段日志与产物列表。'],
    ]
    return '\n'.join([r'\begin{itemize}[itemsep=16pt,topsep=16pt,parsep=10pt]']+[r'\item '+x for x in items[i]]+[r'\end{itemize}',''])

def manuscript(cfg):
    opt='UTF8,a4paper,fontset=windows,'+str(cfg['font'])+'pt'+(',twocolumn' if cfg['twocol'] else '')
    s=r'\documentclass['+opt+r']{ctexart}'+'\n'
    geom='margin='+str(cfg['margin'])+'mm'+(',top=25.4mm,bottom=25.4mm' if not cfg['twocol'] else '')
    s+=r'\usepackage['+geom+r']{geometry}'+'\n'
    s+=r'''\usepackage{graphicx,float,booktabs,amsmath,amssymb,enumitem,array}
\usepackage{titlesec}
\usepackage[hidelinks]{hyperref}
\setlength{\parskip}{10pt}
\setlength{\columnsep}{7mm}
\titleformat{\section}{\Large\bfseries}{\thesection}{0.6em}{}
'''
    s+=r'\title{\Huge '+cfg['title']+'}\n'+r'''\author{texopt 综合排版合成演示}
\date{}
\begin{document}
\maketitle
\begin{abstract}
本报告为人工构造的长篇排版演示稿，正文、图表与数值均为合成内容，不是真实发表论文或实测研究结果。
文稿围绕登记、检查、窗口划分、汇总、异常恢复和归档形成完整说明，故意混入多种可修复排版问题。
原稿形成后冻结内容，后续仅允许调整白名单内的排版命令，并对整篇重新编译与复核。
\end{abstract}
\noindent\textbf{关键词：}合成记录；状态核对；窗口汇总；异常恢复；内容追溯

'''
    for i,title in enumerate(cfg['sections']):
        s+=r'\section{'+(r'\Huge ' if i in (2,5) else '')+title+'}\n'
        ps=paragraphs(cfg,i)
        for j,p in enumerate(ps):
            if (i,j) in [(1,2),(4,3)]:s+='{'+r'\Large '+p+'}\n\n'
            else:s+=p+'\n\n'
            if (i,j)==(0,2):s+=figure(cfg,0)
            if (i,j)==(1,1):s+=table(cfg,0)
            if (i,j)==(1,3):s+=listing(0)
            if (i,j)==(2,2):s+=r'\vspace{18mm}'+'\n\n'
            if (i,j)==(2,3):s+=figure(cfg,1)
            if (i,j)==(3,1):
                s+=r'''有效集合记为$V_w$，其中每个成员都已通过指定字段检查。示例汇总量为
\begin{equation}
 \mu_w=\frac{1}{|V_w|}\sum_{i\in V_w}x_i,\qquad |V_w|>0.
\label{eq:mean}
\end{equation}
当$V_w$为空时保留空集合状态。以相同集合定义偏差量为
\begin{equation}
 d_w=\frac{1}{|V_w|}\sum_{i\in V_w}|x_i-\mu_w|.
\label{eq:deviation}
\end{equation}
两式只解释构造样例的计算口径，不表达任何真实系统的误差或性能界限。

'''
            if (i,j)==(3,3):s+=listing(1)
            if (i,j)==(4,1):s+=table(cfg,1)
            if (i,j)==(4,3):s+=figure(cfg,2)
            if (i,j)==(4,2):s+=r'\vspace{20mm}'+'\n\n'
            if (i,j)==(5,1):s+=table(cfg,2)
            if (i,j)==(5,3):s+=figure(cfg,3)
            if (i,j)==(6,1):s+=figure(cfg,4)
            if (i,j)==(6,3):
                token='SYNTHETIC'+cfg['link'].replace('-','').upper()+'WINDOWMEMBERSHIPCONFIGURATIONARCHIVECHECKPOINTIDENTIFIERFORCOMPLETECONTENTTRACEABILITY'
                s+='下面是冻结的示例追溯编号，允许可选断行但不允许缩写：\n\n'+token+'。\n\n'
                s+='示例归档地址为：\n\n'+r'\url{https://example.org/synthetic/'+cfg['link']+'/archive/configuration/ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789}'+'\n\n'
                s+=listing(2)
            if (i,j)==(6,2):s+=r'\vspace{16mm}'+'\n\n'
        # 同一节连续论述中误插分页；不设置章节、附录或清空图表边界。
        if i==3:
            s+='% 人工注入：连续说明中的误分页，不承担结构边界作用。\n'+r'\newpage'+'\n'
            s+='本节补充说明：运行失败时应保留此前所有已经完成的检查，不应为得到一份完整表格而跳过未通过的阶段。恢复后的产物应重新进行清单核对，并在相同的输入和配置下与完整运行结果比较。此段延续本节的恢复约定，不是另一个独立章节。\n\n'
        if i==4:s+=r'处理流程见图\ref{fig:f1}，示例曲线见图\ref{fig:f2}，状态分布见图\ref{fig:f3}；窗口计数见表\ref{tab:t2}，计算定义见式\eqref{eq:mean}与式\eqref{eq:deviation}。'+'\n\n'
        if i==6:s+=r'异常路径和归档清单分别见图\ref{fig:f4}、图\ref{fig:f5}；恢复条件见表\ref{tab:t3}。'+'\n\n'
    return s+r'\end{document}'+'\n'

def pilot(key, cfg):
    folder=HERE/'pilots'/key;folder.mkdir(parents=True,exist_ok=True)
    (folder/'figs').mkdir(exist_ok=True)
    for i in range(5):
        p=folder/'figs'/f'figure{i+1}.pdf'
        if not p.exists():asset(p,cfg,i)
    src=manuscript(cfg);(folder/'main.tex').write_text(src,encoding='utf-8')
    r=engine.compile_tex(str(folder/'main.tex'),passes=2)
    if not r.ok:raise RuntimeError(str(r.first_error)+'\n'+r.log[-2000:])
    before=len(fitz.open(folder/'main.pdf'))
    # 仅用于生成前容量预估；这份试排不作为模型输出或最终结果交付。
    estimate=src
    for fn in [actions.inject_quality_macros,actions.normalize_title,actions.normalize_heading_size,
               actions.normalize_local_font_size,actions.remove_excessive_vspace,actions.reduce_list_spacing,
               actions.remove_manual_pagebreak,actions.normalize_parskip,actions.break_long_urls,
               actions.fix_table_width,actions.balance_pages]:
        val=fn(estimate)
        if val[1]:estimate=val[0]
    val=actions.add_hyphenation_points(estimate,80,4)
    if val[1]:estimate=val[0]
    val=actions.sanitize_float_specs(estimate,'tbp',True)
    if val[1]:estimate=val[0]
    for n in range(1,6):
        val=actions.set_fig_width(estimate,r'\linewidth',n)
        if val[1]:estimate=val[0]
    (folder/'capacity.tex').write_text(estimate,encoding='utf-8')
    rr=engine.compile_tex(str(folder/'capacity.tex'),passes=2)
    if not rr.ok:raise RuntimeError(str(rr.first_error)+'\n'+rr.log[-2000:])
    after=len(fitz.open(folder/'capacity.pdf'))
    info={'case':key,'draft_only':True,'before_pages':before,'layout_capacity_pages':after,'characters':len(src),'paragraphs_per_section':cfg['paragraphs']}
    write(folder/'capacity_check.json',info);print(json.dumps(info,ensure_ascii=False),flush=True)

def freeze(key,cfg):
    dest=OUT/key;src=dest/'原始源码'
    if src.exists():raise FileExistsError('拒绝覆盖冻结原稿：'+str(src))
    pilot_dir=HERE/'pilots'/key
    data=json.loads((pilot_dir/'capacity_check.json').read_text(encoding='utf-8'))
    assert 7<=data['before_pages']<=9 and 7<=data['layout_capacity_pages']<=9,data
    assert (pilot_dir/'main.tex').read_text(encoding='utf-8')==manuscript(cfg)
    (src/'figs').mkdir(parents=True)
    shutil.copy2(pilot_dir/'main.tex',src/'main.tex')
    for p in (pilot_dir/'figs').glob('*.pdf'):shutil.copy2(p,src/'figs'/p.name)
    write(dest/'合成来源与原稿清单.json',{'synthetic':True,'date':'2026-12-04','title':cfg['title'],
        'generator':'workbench/long_showcase_20261204/build_originals.py','frozen_original_hashes':{p.relative_to(src).as_posix():sha(p) for p in src.rglob('*') if p.is_file()},
        'deliberate_layout_defects':['绝对图宽超过实际栏宽或版心']+(['超宽表格'] if cfg['twocol'] else [])+['局部大字号','章节字号超大','过大列表间距','过大正向垂直间距','连续正文误分页','长编号不可断行','长URL不可断行','H强排与不稳定浮动参数','标题超大与段距偏大'],
        'content_policy':'合成正文与图表生成后冻结；优化只在workbench副本执行白名单排版动作。','generation_capacity_check':data})
    print('FROZEN '+key,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['pilot','freeze']);ap.add_argument('key',nargs='?',default='all');ap.add_argument('--jobs',type=int,default=1);a=ap.parse_args()
    selected=[(key,cfg) for key,cfg in CASES.items() if a.key in ('all',key)]
    if a.jobs>1:
        with ThreadPoolExecutor(max_workers=min(a.jobs,3)) as pool:
            futures=[pool.submit(pilot if a.mode=='pilot' else freeze,k,c) for k,c in selected]
            for f in futures:f.result()
    else:
        for key,cfg in selected:(pilot if a.mode=='pilot' else freeze)(key,cfg)
