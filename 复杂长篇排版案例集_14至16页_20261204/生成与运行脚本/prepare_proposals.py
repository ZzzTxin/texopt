"""保存本轮实际页面审阅后的结构化提案；不直接编辑论文。"""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from content import CASES
from texopt import whitelist

HERE=Path(__file__).resolve().parent
def item(ident,issue,location,reason,action,params,target=None):
    r=dict(id=ident,issue=issue,location=location,severity='moderate',reason=reason,action=action,params=params)
    if target:r['target']=target
    assert whitelist.validate(action,dict(params,**({'target':target} if target else {})))['ok'],r
    return r

def main():
    keys=list(CASES)
    single=[
      item('portrait-scale','page_rhythm','规则稿第7页纵向恢复协议图（float#8）','第7页主要由两张图占据，纵向流程仍有重排空间；从0.4降至0.32页高，预计内部文字约11.5pt仍可读，只缩放同一原图，检查整篇密度与浮动队列。','reduce_oversized_figures',{'max_height_frac':.32,'subfig_max_sum':.95}),
      item('table1-context','table_text_relation','规则稿第2页表1与输入登记章节','表1当前早于所属第2节标题进入页顶，试验页底让输入说明先出现，正文与单元格完全不变。','set_float_spec',{'spec':'!b'},'table#2'),
      item('table2-context','table_text_relation','规则稿第4页表2与第5节标题','表2在第5节标题之前浮到页顶，试验页底恢复先说明后读表的路径，并检查后续页变化。','set_float_spec',{'spec':'!b'},'table#4'),
      item('pair-after-conflicts','figure_text_relation','规则稿第9页并排图与第8节说明','并排图在页顶，第8节冲突说明从前页接续；试验页底，保留子图标签和两张原图，观察内容是否更连贯。','set_float_spec',{'spec':'!b'},'figure#11'),
      item('budget-context','table_text_relation','规则稿第12页表6与资源章节','资源表在第11节标题之前出现；试验页底位置，保持表中恢复条件与数值不变。','set_float_spec',{'spec':'!b'},'table#15'),
    ]
    docs={keys[0]:single}
    for key in keys[1:]:
        doc=[]
        for n in [1,2,4,6,9,10,11]:
            doc.append(item(f'width-{n}','column_overflow',f'includegraphics#{n}，规则稿多处页顶与邻栏边界',
              '页面和编译行共同确认绝对104–110mm宽度超过约76.1mm实际栏宽。逐张改为本栏宽，保持文件、比例、坐标与图注，原图字符不再覆盖邻栏。',
              'set_fig_width',{'width':r'\linewidth'},f'fig#{n}'))
        doc.append(item('flow-after-intro','figure_text_relation','规则稿首页图1位于摘要旁',
          '流程图解释正文处理路径，页底位置有助于先阅读摘要和任务边界再看流程，逐篇检验实际接受结果。','set_float_spec',{'spec':'!b'},'figure#1'))
        if key==keys[1]:
            doc.append(item('retry-local-font','mixed_typography','第2、6、9、10、12节与标题',
              '规则初次归一字号被评分回滚，图片越栏修复后页面状态已改变；重试白名单归一，消除正文大字号突变及章节超限。','normalize_local_font_size',{}))
            doc.append(item('retry-pagebreak','reading_continuity','第1节图表之前的普通正文分页',
              '该分页不承担章节或图表边界，规则初次评分拒绝；当前布局改变后重试受保护动作，仍逐步全局验收。','remove_manual_pagebreak',{}))
        else:
            doc.append(item('retry-large-vspace','reading_continuity','第3、6、12节15/17/16mm额外空白',
              '当前仍保留三处大正向间距，规则初次因全局分回退而保留。修正图片宽度后重新试验，以实际整篇编译决定保留。','remove_excessive_vspace',{'min_pt':28.35}))
        docs[key]=doc
    for key,items in docs.items():
        d={'schema':'texopt.proposals/v1','round':1,'assessment':'已审阅完整请求包和全篇缩略图，结合源码目标定位逐项修复复杂浮动队列与残余布局；所有操作只提出白名单候选，编译评分决定接受或回滚。','proposals':items}
        (HERE/f'proposals_{key[:2]}_round1.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
        print(key,len(items),flush=True)

if __name__=='__main__':main()
