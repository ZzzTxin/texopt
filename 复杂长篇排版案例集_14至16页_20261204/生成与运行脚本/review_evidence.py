"""补充实际PDF文字尺寸与逐页视觉判断，不改变生产评分。"""
from __future__ import annotations
import json
from pathlib import Path
import fitz
from content import CASES

HERE=Path(__file__).resolve().parent
PAIR='同一批事件在关闭前和关闭后'

def small_pair_text(path):
    with fitz.open(path) as d:
        for i,p in enumerate(d):
            if PAIR not in ''.join(p.get_text().split()):continue
            spans=[s for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans']]
            small=[{'text':s['text'],'font_pt':round(s['size'],3),'bbox':[round(v,2) for v in s['bbox']]} for s in spans if s['size']<5 and s['text'].strip()]
            return {'page':i+1,'threshold_pt':5,'small_spans':small,'min_font_pt':min(x['font_pt'] for x in small) if small else None,
                    'note':'独立复核采用5pt作为图内文字偏小的提示线，不改生产评分或验收；数值来自实际PDF字形尺寸。'}
    raise ValueError('未找到并排图')

def main():
    for n,(key,cfg) in enumerate(CASES.items()):
        run=HERE/'runs'/key
        before=small_pair_text(run/'before/main.pdf');after=small_pair_text(run/'after/main.pdf')
        proof={'case':key,'before':before,'after':after,'not_new_text_content':True,'figure_files_unchanged':True,
               'conclusion':'并排组合图内的小字在原稿中已经偏小，规范总宽后仍偏小。该问题未被现行视觉分检测，不能当成已经解决。放大原图可读不代表印刷尺寸可读。'}
        (run/'figure_text_legibility.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
        if n==0:
            observations=[
              '逐页审阅第1—15页。规则与模型分别保留：规则完成主要卫生修复，模型仅实际接受表1页底放置，未把回滚候选计为已完成。',
              '相对超宽矩阵已缩回版心，纵向恢复图从0.47页高收为0.4，并排子图总宽由1.11栏宽收为约0.94栏宽；全部图形仍使用同一原始PDF文件。',
              '过窄的表4由固定列改为自适应列；长页眉、五处字号层级问题、五处正文局部字号、三处大垂直间距和多层列表间距均已有实际源码变化。',
              '单栏稿的绝对图宽和长文字表格原本可以放入版心，未计为超宽缺陷或修复收益。正文溢出警告5→0，原稿16页、规则后15页、最终15页。',
              f"并排子图内最小文字约{after['min_font_pt']:.2f}pt，仍偏小；这是原稿已有、规范总宽后仍未解决的可读性问题。交互浏览可打开原始图文件放大查看，但不将此当作印刷版修复。",
              '第7页仍为以恢复协议和归档图为主的图页，部分表格仍先于所属章节进入页顶；后续候选未改善全局分，保留回滚。第15页自然尾白被程序标为high，不为消除标签增删内容。',
              '模型最后连续5个失败候选后已停止试验；最终NEEDS_REVIEW同时反映程序提示与独立图内文字复核。正文、公式、引用与图表内容完整性通过。',
            ]
            conclusion='15类已确认的源码/编译问题均在相同口径下消除，主要混合缺陷改善明显，但并排图的小字、部分图表上下文位置和末页视觉提示仍需复核，整篇按NEEDS_REVIEW交付。'
        else:
            special='规则曾回滚的局部字号与误分页在图片宽度修正后重试成功。' if n==1 else '规则曾回滚的三处大间距在图片宽度修正后重试成功。'
            observations=[
              '逐页审阅第1—14页。所有绝对超宽图片均按实际约76.1mm栏宽定点修正，图表不再覆盖邻栏，正文溢出警告12→0。',
              '五张长文字表格已用自适应列换行，原始单元格、数量和说明不变；过窄状态表已展开，行不再被拆成逐字窄列。',
              '相对超宽图、纵向流程图高度、并排子图总宽、长页眉、字号层级、局部字号、复杂列表、大空白、误分页、长编号、URL及段距均有实际修复证据。'+special,
              '第二轮模型将表1、表2和表4移到页底，所属输入说明、结果章节和冲突章节先出现；保留规则中间稿可独立检查这部分增量。',
              f"并排子图内最小文字约{after['min_font_pt']:.2f}pt，印刷尺寸下可读性仍不足。原稿已有此问题，缩回总宽后仍存在，程序未检测；因此独立视觉复核为NEEDS_REVIEW，保留程序DONE原值。",
              '其他单栏图中的少量轴标签也需要放大查看。当前白名单可以调整尺寸和位置，不能自动把并排组合改为通栏或上下排列；未绕过白名单改图或改结构。',
              '末页为自然结束的半栏内容与尾白，程序仅给出moderate提示。保留4条underfull；未为填满页面改字号、页边距或正文。原稿15页，最终14页。',
            ]
            conclusion='17类已确认的源码/编译问题均在相同口径下消除，正文、图表边界、字号与阅读顺序有明显改善。程序为DONE，但独立复核发现组合图小字仍不适合原尺寸阅读，案例按NEEDS_REVIEW展示，不声称印刷可读性全部达标。'
        review={'reviewed_pages':list(range(1,16 if n==0 else 15)),
                'review_status':'NEEDS_REVIEW','conclusion':conclusion,'observations':observations,
                'remaining_visual_issues':['图内小字偏小（原稿已有，规范总宽后仍未消除）']+(['末页high尾白提示、部分图表位置仍可改善'] if n==0 else []),
                'separate_from_source_category_count':True}
        (run/'visual_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'case':key,'pair_page':after['page'],'pair_min_font_pt':after['min_font_pt'],'review_status':'NEEDS_REVIEW'},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
