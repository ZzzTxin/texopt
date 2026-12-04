"""导出完整稿、内容定位对照、中文说明和可离线浏览的交互页面。"""
from __future__ import annotations
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import zipfile

import fitz
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from content import CASES

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'长篇综合排版案例集_20261204'
FONT='C:/Windows/Fonts/msyh.ttc'
BLUE=(.08,.22,.36)

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def compact(s):return re.sub(r'\s+','',s).replace('\u00ad','').replace('-','')

def findpage(doc,phrase):
    needle=compact(phrase)
    for i,p in enumerate(doc):
        if needle in compact(p.get_text()):return i
    raise ValueError('无法定位内容：'+phrase)

def comparisons(key,docs):
    probes=[('首页标题、局部格式与正文密度',None),
            (('表1：超宽文字列与内容换行' if CASES[key]['twocol'] else '表1：相邻正文、局部字号与列表'),'输入字段与检查范围'),
            ('图2：实际栏宽与图文位置','六个窗口的固定示例值'),
            ('后段：追溯编号、长链接与列表','SYNTHETIC'+CASES[key]['link'].replace('-','').upper())]
    return [{'label':label,'pages':[0 if phrase is None else findpage(d,phrase) for d in docs],'anchor':phrase} for label,phrase in probes]

def panel(docs,pages,path,title,labels=('混乱原稿','模型处理后')):
    result=fitz.open();p=result.new_page(width=1260,height=940)
    p.insert_font(fontname='zh',fontfile=FONT)
    p.draw_rect(p.rect,fill=(.94,.96,.98),color=(.94,.96,.98))
    p.insert_text((24,29),title,fontname='zh',fontsize=18,color=BLUE)
    for c,(d,n,label) in enumerate(zip(docs,pages,labels)):
        x=20+c*620
        pagelabel=f'｜第{n+1}页 / 共{len(d)}页' if n<len(d) else f'｜无对应页（共{len(d)}页）'
        p.insert_text((x+8,58),label+pagelabel,fontname='zh',fontsize=14,color=BLUE)
        rect=fitz.Rect(x,76,x+600,924)
        if n<len(d):
            p.draw_rect(rect,fill=(1,1,1),color=(.8,.84,.89))
            p.show_pdf_page(rect,d,n)
        else:p.insert_text((x+20,150),'此版本已在前页结束，内容未删除。',fontname='zh',fontsize=15)
    result.subset_fonts();result.save(path,garbage=4,deflate=True)
    p.get_pixmap(dpi=110,alpha=False).save(path.with_suffix('.png'));result.close()

def contact(doc,path):
    w=310;h=465;cols=4;rows=(len(doc)+cols-1)//cols
    can=Image.new('RGB',(cols*w,rows*h),'#e4eaf1');dr=ImageDraw.Draw(can);f=ImageFont.truetype(FONT,16)
    for i,p in enumerate(doc):
        pix=p.get_pixmap(dpi=48,alpha=False);im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);im.thumbnail((w-10,h-30))
        x=(i%cols)*w+5;y=(i//cols)*h+25
        can.paste(im,(x,y));dr.text((x,y-22),f'第{i+1}页',font=f,fill='#183a57')
    can.save(path)

def document(title):
    d=Document();s=d.sections[0];s.page_width=Cm(21);s.page_height=Cm(29.7)
    s.top_margin=Cm(1.8);s.bottom_margin=Cm(1.7);s.left_margin=Cm(2);s.right_margin=Cm(2)
    for name in ['Normal','Body Text','Caption','Title','Heading 1','Heading 2']:
        st=d.styles[name];st.font.name='Calibri';st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'微软雅黑' if name.startswith('Heading') or name=='Title' else '宋体')
        st.font.size=Pt(10.5 if name in ['Normal','Body Text'] else 13)
    d.styles['Title'].font.size=Pt(22)
    d.styles['Normal'].paragraph_format.line_spacing=1.15
    d.styles['Normal'].paragraph_format.space_after=Pt(6)
    for name in ['Title','Heading 1','Heading 2']:d.styles[name].font.color.rgb=RGBColor.from_string('173C60')
    d.add_heading(title,0);d.add_paragraph('2026年12月4日｜长篇综合合成案例｜实际编译与逐页视觉复核')
    s.footer.paragraphs[0].text='texopt 长篇综合排版案例集 · 合成内容'
    return d

def table(d,headers,rows):
    t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid'
    for c,x in zip(t.rows[0].cells,headers):c.text=str(x)
    for row in rows:
        for c,x in zip(t.add_row().cells,row):c.text=str(x)
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(3)
                for run in p.runs:run.font.size=Pt(9)

def metrics(b,r,a):
    rows=[['完整论文页数',b['pages'],r['pages'],a['pages']]]
    for k,name in [('overfull','溢出行'),('underfull','欠满行'),('vbox','垂直盒警告'),('floats','浮动警告')]:rows.append([name,b['counts'][k],r['counts'][k],a['counts'][k]])
    for k,name in [('p','P 缺陷量'),('i','I 干预代价'),('m1','M1 = 15P + I'),('m2','M2 软视觉评分')]:rows.append([name]+[f"{x['score'][k]:.3f}" for x in [b,r,a]])
    return rows

def report(key):
    cfg=CASES[key];folder=OUT/key;run=HERE/'runs'/key
    b=read(run/'before.json');r=read(run/'rule.json');a=read(run/'final.json');review=read(run/'visual_review.json')
    assert a['integrity']['pass'] and a['stable_recompile']
    assert all(7<=x['pages']<=9 for x in [b,a])
    shutil.copy2(run/'rule.pdf',folder/'规则闭环后.pdf')
    shutil.copy2(run/'rule.tex',folder/'运行证据/规则闭环后.tex')
    for name in ['visual_review.json','request_for_review.json','advisory_for_review.json']:
        shutil.copy2(run/name,folder/'运行证据'/name)
    for name in ['model_restart.json','before_geometry.json','rule_geometry.json','after_geometry.json','提案位置说明更正.json']:
        if (run/name).exists():shutil.copy2(run/name,folder/'运行证据'/name)
    for path in run.glob('*compile.txt'):shutil.copy2(path,folder/'运行证据'/path.name)
    compare=folder/'页面对比';compare.mkdir(exist_ok=True)
    docs=[fitz.open(folder/name) for name in ['原稿.pdf','规则闭环后.pdf','模型处理后.pdf']]
    anchors=comparisons(key,docs)
    pairs=fitz.open()
    for i,anchor in enumerate(anchors):
        path=compare/f'{i+1:02d}_关键内容对比.pdf'
        panel([docs[0],docs[2]],[anchor['pages'][0],anchor['pages'][2]],path,anchor['label'])
        with fitz.open(path) as dd:pairs.insert_pdf(dd)
    pairs.save(compare/'关键内容前后对比.pdf',garbage=4,deflate=True);pairs.close()
    allpages=fitz.open()
    for i in range(max(len(docs[0]),len(docs[2]))):
        path=compare/f'逐页_{i+1:02d}.pdf'
        panel([docs[0],docs[2]],[i,i],path,'完整论文逐页对照｜相同页码，内容会随排版流动')
        with fitz.open(path) as dd:allpages.insert_pdf(dd)
    allpages.save(compare/'全部页面前后对照.pdf',garbage=4,deflate=True);allpages.close()
    for name,doc in zip(['原稿','规则闭环后','模型处理后'],docs):contact(doc,compare/(name+'_全篇缩略图.png'))
    web=folder/'浏览图片';web.mkdir(exist_ok=True)
    for prefix,doc in zip(['before','rule','after'],docs):
        for i,p in enumerate(doc):p.get_pixmap(dpi=100,alpha=False).save(web/f'{prefix}_{i+1:02d}.png')
    d=document(cfg['title']+'｜优化前后说明')
    d.add_heading('1. 本例的长度与问题分布',1)
    d.add_paragraph(f"本例是人工构造的完整技术报告：原稿{b['pages']}页，规则闭环后{r['pages']}页，模型处理后{a['pages']}页；包含8个章节、5张矢量示意图、3张表、2个显示公式与多处列表。各数值均为演示内容，不是真实发表论文或实验结果。")
    table(d,['位置','原稿问题','核对对象'],[
        ['首页及第1节','标题过大、绝对图宽与正文层级不协调','标题、首图与正文连续性'],
        ['第2—3节',('表格横向越界、' if cfg['twocol'] else '')+'局部字号、列表过疏、过大空白、章节字号','表1、输入检查列表与窗口说明'],
        ['第4—5节','正文误分页、强制浮动、状态图越界与额外垂直间距','公式、恢复说明、表2与状态图'],
        ['第6—7节',('恢复表越界、' if cfg['twocol'] else '')+'图形超宽、长编号与长URL溢出、列表间距','表3、图4—5与追溯凭据'],
    ])
    d.add_heading('2. 规则闭环与模型实际贡献',1)
    accepted=[x for x in a['records'] if x['accepted']]
    model=[x for x in accepted if x.get('source')=='llm']
    d.add_paragraph(f"沿用当前生产优化器、动作白名单与全局验收。规则接受{sum(x.get('source')=='rule' for x in accepted)}项，模型提案实际接受{len(model)}项。规则中间稿单独保存，避免把规则完成的工作都归因于模型。模型依据真实页面、请求包与源码对象定位，继续处理自动阈值未覆盖的栏宽与浮动布局问题。")
    d.add_paragraph('没有设置压页目标，没有调整全局正文基础字号或页边距。原稿冻结后不删改正文、公式、引用、题注与图表数据；各图形文件逐字节保持一致。图形只调整显示宽度与浮动参数，不重绘。')
    if (run/'model_restart.json').exists():
        d.add_paragraph('参数重试说明：初次规则稿使用默认间隔12的断词点，编号仍溢出41.21144pt。旧规则分支已完整归档；模型从相同冻结原稿先提出间隔4的白名单断词，再重放规则闭环和定点布局提案。这里的规则中间稿展示初次诊断结果，最终动作表仅统计实际采用分支，没有把两条分支的动作重复累计。')
    table(d,['来源','动作记录','保留结果'],[['模型提案' if x.get('source')=='llm' else '规则',x['action'],'接受' if x['accepted'] else '回滚'] for x in a['records']])
    d.add_heading('3. 完整文档的实测变化',1)
    table(d,['指标','原稿','规则后','模型后'],metrics(b,r,a))
    d.add_paragraph('评分越小越好。当前实际验收先检查硬约束，再比较M1，仅在M1相同时比较M2。M1下降不能推出每项视觉指标均改善；下表与原始状态均完整保留，不改权重或隐藏回滚。')
    d.add_heading('4. 按相同内容定位的前后效果',1)
    for i,x in enumerate(anchors):
        d.add_heading(x['label'],2)
        d.add_paragraph(f"原稿第{x['pages'][0]+1}页，对应模型处理后第{x['pages'][2]+1}页。比较的是同一对象或内容位置；分页变化不表示内容被删除。")
        d.add_picture(str(compare/f'{i+1:02d}_关键内容对比.png'),width=Cm(16.8))
    d.add_heading('5. 全文视觉复核与未决项',1)
    d.add_paragraph(review['conclusion'])
    for item in review['observations']:d.add_paragraph(item,style='List Bullet')
    d.add_paragraph('程序状态：'+a['program_status']+'；视觉复核结论：'+review['review_status']+'。正常的末页留白继续保留，程序标记不被人工改写。')
    if a['visual_defects']:table(d,['页码','检测标签','级别'],[[x.get('page'),x['kind'],x['severity']] for x in a['visual_defects']])
    d.add_heading('6. 完整性与复现',1)
    table(d,['检查','结果'],[[k,'通过' if v else '未通过'] for k,v in a['integrity'].items() if k not in ('synthetic','pass')])
    d.add_paragraph('归一化正文检查属于严格文本保持核对，不是语义等价证明。最终稿连续重编译确认页数、日志计数与评分稳定。原始源码与模型处理后源码均可在各自目录内执行两遍 xelatex -interaction=nonstopmode -halt-on-error main.tex。需要TeX Live与Windows中文字体。')
    d.save(folder/'优化前后总结.docx')
    (folder/'编译说明.txt').write_text('合成内容，非真实发表论文。\n主文件：main.tex\n编译器：XeLaTeX。需要TeX Live及Windows中文字体。\n在原始源码或模型处理后源码目录中运行两遍：\nxelatex -interaction=nonstopmode -halt-on-error main.tex\n三个阶段的完整PDF分别为原稿.pdf、规则闭环后.pdf、模型处理后.pdf。\n',encoding='utf-8')
    for dd in docs:dd.close()
    item={'id':key,'title':cfg['title'],'pages':[b['pages'],r['pages'],a['pages']],
          'counts':{'before':b['counts'],'rule':r['counts'],'after':a['counts']},
          'scores':{'before':b['score'],'rule':r['score'],'after':a['score']},
          'rule_accepted':sum(x.get('source')=='rule' for x in accepted),'model_accepted':len(model),
          'rejected':sum(not x['accepted'] for x in a['records']),'program_status':a['program_status'],
          'review_status':review['review_status'],'anchors':anchors,'integrity_pass':a['integrity']['pass'],
          'pdf_sha256':{name:sha(folder/name) for name in ['原稿.pdf','规则闭环后.pdf','模型处理后.pdf']}}
    write(folder/'运行证据/展示索引.json',item)
    return item

def browser(items):
    payload=json.dumps(items,ensure_ascii=False).replace('</','<\\/')
    source='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>texopt 长篇综合案例｜前后对照</title>
<style>*{box-sizing:border-box}body{margin:0;background:#e8edf3;color:#18344e;font:15px/1.6 "Microsoft YaHei",sans-serif}header{padding:20px 28px;background:#163955;color:white}h1{margin:0;font-size:24px}header p{margin:5px 0 0;color:#d4e3ee}nav{background:white;padding:15px 24px;position:sticky;top:0;z-index:5;box-shadow:0 2px 8px #0001}select,button{font:inherit;padding:7px 11px;margin:3px;border:1px solid #bbcbd8;border-radius:6px;background:white;color:#173b58}button{cursor:pointer}button:hover{background:#e5eff7}.info{margin:8px 0;color:#476176}.anchors{display:flex;flex-wrap:wrap;gap:5px}.anchors button{font-size:13px}.panes{display:grid;grid-template-columns:1fr 1fr;gap:18px;padding:20px;align-items:start}.pane{background:#fff;border-radius:8px;box-shadow:0 3px 14px #0001;overflow:hidden}.tools{padding:9px 12px;background:#f6f9fc;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap}.pane img{display:block;width:100%;height:auto}.note{padding:0 24px 24px;color:#536c81}a{color:#17689b}@media(max-width:780px){.panes{padding:8px;gap:8px}.tools{font-size:12px}select,button{padding:5px}h1{font-size:19px}}</style>
<header><h1>长篇综合排版案例 · 完整稿前后对照</h1><p>三个合成报告，每份7–9页，多类问题分布在整篇。正文、公式、数据与原图保持。</p></header>
<nav><label>案例 <select id="case"></select></label><label>左侧阶段 <select id="stage"><option value="0">混乱原稿</option><option value="1">规则闭环后</option></select></label><button id="sync">按相同页码对照</button><div class="info" id="info"></div><div class="anchors" id="anchors"></div></nav>
<main class="panes"><section class="pane"><div class="tools"><b id="leftTitle"></b><span><button id="lp">上一页</button><select id="leftPage"></select><button id="ln">下一页</button></span><a id="leftPdf" target="_blank">完整PDF</a></div><img id="leftImg" alt="左侧完整论文页面"></section><section class="pane"><div class="tools"><b>模型处理后</b><span><button id="rp">上一页</button><select id="rightPage"></select><button id="rn">下一页</button></span><a id="rightPdf" target="_blank">完整PDF</a></div><img id="rightImg" alt="模型处理后完整论文页面"></section></main>
<p class="note">点击上方问题按钮，可跳到两个版本的相同内容；左右页码可独立选择。分页会随图表重排变化。全部内容为合成演示，状态与未决项详见各例Word总结和运行证据。</p>
<script>const data=__DATA__;const $=id=>document.getElementById(id);let ci=0,si=0,lp=0,rp=0;const prefixes=['before','rule','after'],names=['原稿.pdf','规则闭环后.pdf','模型处理后.pdf'];data.forEach((c,i)=>{const o=new Option(c.id,i);$('case').add(o)});function options(el,n,v){el.innerHTML='';for(let i=0;i<n;i++)el.add(new Option('第 '+(i+1)+' / '+n+' 页',i));el.value=v}function paint(){const c=data[ci];lp=Math.max(0,Math.min(lp,c.pages[si]-1));rp=Math.max(0,Math.min(rp,c.pages[2]-1));options($('leftPage'),c.pages[si],lp);options($('rightPage'),c.pages[2],rp);$('leftTitle').textContent=si?'规则闭环后':'混乱原稿';$('leftImg').src=encodeURI(c.id+'/浏览图片/'+prefixes[si]+'_'+String(lp+1).padStart(2,'0')+'.png');$('rightImg').src=encodeURI(c.id+'/浏览图片/after_'+String(rp+1).padStart(2,'0')+'.png');$('leftPdf').href=encodeURI(c.id+'/'+names[si])+'#page='+(lp+1);$('rightPdf').href=encodeURI(c.id+'/'+names[2])+'#page='+(rp+1);$('info').textContent=`页数：${c.pages.join(' → ')}；溢出行：${c.counts.before.overfull} → ${c.counts.after.overfull}；接受模型提案 ${c.model_accepted} 项；程序状态 ${c.program_status}`;$('anchors').innerHTML='';c.anchors.forEach(a=>{const b=document.createElement('button');b.textContent=a.label;b.onclick=()=>{lp=a.pages[si];rp=a.pages[2];paint()};$('anchors').appendChild(b)})}$('case').onchange=e=>{ci=+e.target.value;lp=rp=0;paint()};$('stage').onchange=e=>{si=+e.target.value;lp=0;paint()};$('leftPage').onchange=e=>{lp=+e.target.value;paint()};$('rightPage').onchange=e=>{rp=+e.target.value;paint()};$('lp').onclick=()=>{lp--;paint()};$('ln').onclick=()=>{lp++;paint()};$('rp').onclick=()=>{rp--;paint()};$('rn').onclick=()=>{rp++;paint()};$('sync').onclick=()=>{rp=lp;paint()};paint();</script></html>'''
    (OUT/'打开查看_交互前后对照.html').write_text(source.replace('__DATA__',payload),encoding='utf-8')

def overall(items):
    d=document('三个长篇综合排版案例｜总体总结')
    d.add_paragraph('本次在旧案例之外新增三份完整技术报告。每份将图表宽度、正文卫生、字号层级、列表间距、浮动布局与长凭据断行混合设置，问题分散在前段、中段和后段；原稿与处理稿均在7–9页范围。所有报告和数值均为合成演示。')
    table(d,['案例','原稿→规则→模型页数','溢出行','规则接受','模型接受'],[[x['id'],'→'.join(map(str,x['pages'])),str(x['counts']['before']['overfull'])+'→'+str(x['counts']['after']['overfull']),x['rule_accepted'],x['model_accepted']] for x in items])
    d.add_heading('建议阅读方式',1)
    d.add_paragraph('先打开根目录“打开查看_交互前后对照.html”，切换案例后点击问题按钮，即可跳到两个版本的对应内容。也可直接打开“综合问题前后效果总览.pdf”，查看按首页、表格、图片和后段追溯信息定位的比较。各例完整PDF单独提供，全部页面前后对照PDF与全篇缩略图用于检查整体变化。')
    d.add_heading('模型在环的可查证部分',1)
    d.add_paragraph('实际执行规则闭环后，读取真实请求包、残余问题与页面图，由模型提出结构化白名单动作。程序逐条执行、整篇编译和重新评分，满足当前验收才保留，变差即回滚。规则中间稿作为第三个版本保留，因此可以独立观察模型阶段的增量，未把预先估算容量的试排当作最终模型输出。')
    d.add_paragraph('模型重点处理绝对图宽与实际栏宽的关系，以及自动规则无法决定的具体浮动位置。双栏稿的104–112mm图宽低于默认150mm阈值，却明显超过实际栏宽，需结合页面和源码对象定点判断。单栏稿的145–149mm图宽也超过其实际版心，使用相同的受控动作验证。')
    d.add_heading('数值与状态',1)
    table(d,['案例','M1 原稿→最终','M2 原稿→最终','程序状态','视觉结论'],[[x['id'],f"{x['scores']['before']['m1']:.3f}→{x['scores']['after']['m1']:.3f}",f"{x['scores']['before']['m2']:.3f}→{x['scores']['after']['m2']:.3f}",x['program_status'],x['review_status']] for x in items])
    d.add_paragraph('硬约束、主评分、软视觉评分与逐页阅读结论分别记录。没有为了展示修改评分权重、全局页边距或基础字号，也没有为了填满末页增删内容。自然末页留白、回滚动作与未决提示均见各例说明。')
    for x in items:
        d.add_heading(x['title'],1)
        rv=read(HERE/'runs'/x['id']/'visual_review.json');d.add_paragraph(rv['conclusion'])
        for ob in rv['observations']:d.add_paragraph(ob,style='List Bullet')
    d.add_heading('完整性与文件交付',1)
    d.add_paragraph('共提供6份原稿/最终完整PDF，另有3份规则中间稿、4份中文Word总结、每例原始与处理后源码、全部页面对照、关键内容对照、完整提案与运行记录。逐例核对冻结原稿哈希、规范化正文、显示公式内容、浮动体指纹与图文件字节；最终连续重编译确认测量稳定。旧案例不覆盖。')
    d.save(OUT/'总体总结.docx')
    overview=fitz.open()
    for x in items:
        with fitz.open(OUT/x['id']/'页面对比/关键内容前后对比.pdf') as dd:overview.insert_pdf(dd)
    overview.save(OUT/'综合问题前后效果总览.pdf',garbage=4,deflate=True);overview.close()

def validate(items):
    for item in items:
        folder=OUT/item['id'];m=read(folder/'合成来源与原稿清单.json')
        for rel,h in m['frozen_original_hashes'].items():
            assert sha(folder/'原始源码'/rel)==h
            if rel!='main.tex':assert sha(folder/'模型处理后源码'/rel)==h
        for name,n in zip(['原稿.pdf','规则闭环后.pdf','模型处理后.pdf'],item['pages']):
            with fitz.open(folder/name) as d:assert len(d)==n
        with zipfile.ZipFile(folder/'优化前后总结.docx') as z:assert z.testzip() is None
        assert item['model_accepted']>0
    result={'status':'pass','synthetic':True,'case_count':3,'page_range':[7,9],
        'all_original_and_final_pdfs_in_range':True,'full_pdfs':9,'word_reports':4,
        'all_final_measurements_stable':True,'originals_unchanged':True,'body_math_figures_preserved':True,
        'each_case_has_actual_accepted_model_proposals':True,'optimizer_core_and_score_weights_changed':False,
        'scope':'交付与内容完整性核验。程序状态、人工视觉结论与剩余提示分别见索引和各例说明。'}
    write(OUT/'交付核验.json',result)

def main():
    items=[report(k) for k in CASES]
    browser(items);overall(items);validate(items)
    write(OUT/'目录索引.json',{'date':'2026-12-04','synthetic':True,'cases':items})
    scripts=OUT/'生成与运行脚本';scripts.mkdir(exist_ok=True)
    shutil.copy2(HERE/'run_environment.json',OUT/'运行环境.json')
    for p in HERE.glob('*.py'):shutil.copy2(p,scripts/p.name)
    for p in HERE.glob('proposals*.json'):shutil.copy2(p,scripts/p.name)
    lines=['# 长篇综合排版案例集（2026-12-04）','','三份均为明确标注的合成技术报告，图表和数值不是真实实验结果。旧案例保留。',
        '','优先打开[交互前后对照](打开查看_交互前后对照.html)，点击问题按钮可定位相同内容。也可看[综合问题前后效果总览](综合问题前后效果总览.pdf)或[总体Word总结](总体总结.docx)。',
        '','| 案例 | 原稿 | 规则后 | 模型后 | 中文说明 |','|---|---|---|---|---|']
    for x in items:
        k=x['id'];b,r,a=x['pages'];lines.append(f'| {k} | [{b}页原稿]({k}/原稿.pdf) | [{r}页规则后]({k}/规则闭环后.pdf) | [{a}页模型后]({k}/模型处理后.pdf) | [Word]({k}/优化前后总结.docx) |')
    lines+=['','每份报告包含8个章节、5张图、3张表、2个显示公式和多处列表。问题混合分布在全文，按首页、超宽表格、越栏图片与长凭据四类内容提供定位对照。',
        '','原稿与最终稿均在7–9页；不以压页为目标，不调整全局页边距与基础字号。正文、公式、引用、题注、表格数据及图文件保持。规则贡献与模型提案分开记录，程序状态和未决项保留。',
        '','各例“页面对比/全部页面前后对照.pdf”按同一页码浏览；“关键内容前后对比.pdf”按相同内容定位，适合分页发生变化后的比较。',
        '','源码使用XeLaTeX连续编译两遍，需要TeX Live及Windows中文字体。脚本依赖本仓库texopt环境，附带归档用于追溯。当前运行使用Windows原生TeX Live；本地适配器仅修正原WSL路径检查，生产动作、评分与验收实现没有修改。']
    (OUT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'out':str(OUT),'cases':[(x['id'],x['pages'],x['model_accepted']) for x in items],'validation':'pass'},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
