"""生成整篇视觉检查图和PDF文字几何的辅助核对；不参与评分与验收。"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import fitz
from content import CASES
from package_cases import contact

HERE=Path(__file__).resolve().parent

def measure(path,twocol):
    doc=fitz.open(path);cross=[];outside=[]
    for n,p in enumerate(doc):
        mid=p.rect.width/2
        for b in p.get_text('dict')['blocks']:
            for line in b.get('lines',[]):
                for s in line['spans']:
                    x0,y0,x1,y1=s['bbox']
                    # 首页有合法通栏标题/摘要；其余页只检查正文区中的跨栏文字。
                    if twocol and n>0 and y0>55 and y1<p.rect.height-55 and x0<mid-10 and x1>mid+10:
                        cross.append({'page':n+1,'bbox':[round(v,2) for v in s['bbox']],'text':s['text'][:100]})
                    if x0<0 or x1>p.rect.width+1:
                        outside.append({'page':n+1,'bbox':[round(v,2) for v in s['bbox']],'text':s['text'][:100]})
    return {'pages':len(doc),'cross_gutter_text_spans_after_first_page':len(cross),'cross_gutter_examples':cross[:20],
            'text_spans_outside_paper':len(outside),'outside_examples':outside[:20],
            'note':'辅助PDF文字几何核对，不覆盖所有图形与阅读顺序问题，不替代逐页目视检查。'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['before','rule','after']);ap.add_argument('key',nargs='?',default='all');a=ap.parse_args()
    for key,cfg in CASES.items():
        if a.key not in ('all',key):continue
        work=HERE/'runs'/key
        pdf=work/'rule.pdf' if a.stage=='rule' else work/a.stage/'main.pdf'
        doc=fitz.open(pdf);contact(doc,work/(a.stage+'_contact.png'))
        for i,p in enumerate(doc):
            p.get_pixmap(dpi=105,alpha=False).save(work/(a.stage+f'_page{i+1:02d}.png'))
        result=measure(pdf,cfg['twocol']);(work/(a.stage+'_geometry.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'case':key,'stage':a.stage,**{k:result[k] for k in ['pages','cross_gutter_text_spans_after_first_page','text_spans_outside_paper']}},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
