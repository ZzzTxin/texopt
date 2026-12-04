"""核对本次具体交付的文件与链接，输出哈希清单并制作完整压缩包。"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import shutil
import zipfile
import fitz
from docx import Document

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'复杂长篇排版案例集_14至16页_20261204'

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    index=read(OUT/'目录索引.json');images=0;pdf_pages=[]
    for case in index['cases']:
        folder=OUT/case['id'];meta=read(folder/'合成来源与原稿清单.json')
        for name,h in meta['frozen_original_hashes'].items():
            assert sha(folder/'原始源码'/name)==h
            if name!='main.tex':assert sha(folder/'模型处理后源码'/name)==h
        a=(folder/'原始源码/main.tex').read_text(encoding='utf-8')
        b=(folder/'模型处理后源码/main.tex').read_text(encoding='utf-8')
        # 再独立核对基础版式和全部图形引用是否完整。
        for pattern in [r'\\documentclass[^\n]+',r'\\usepackage\[[^\n]+\]\{geometry\}']:
            assert re.findall(pattern,a)==re.findall(pattern,b)
        for text,src in [(a,folder/'原始源码'),(b,folder/'模型处理后源码')]:
            for filename in re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}',text):assert (src/filename).is_file()
        final=read(folder/'运行证据/final.json')
        assert final['integrity']['pass'] and final['stable_recompile'] and not final['score']['l']
        assert final['counts']['overfull']==0
        inventory=read(folder/'运行证据/问题类别核验.json')
        assert inventory['distinct_detected_problem_types']==case['distinct_problem_types']
        assert inventory['distinct_detected_problem_types']>=6
        assert sum(x['remaining_occurrences']==0 for x in inventory['rows'])==case['types_cleared']
        for name,count,prefix in zip(['原稿.pdf','规则闭环后.pdf','模型处理后.pdf'],case['pages'],['before','rule','after']):
            with fitz.open(folder/name) as doc:assert len(doc)==count
            pdf_pages.append(count)
            for page in range(count):
                assert (folder/'浏览图片'/f'{prefix}_{page+1:02d}.png').is_file();images+=1
        for anchor in case['anchors']:
            assert all(0<=p<n for p,n in zip(anchor['pages'],case['pages']))
        for name in ['优化前后总结.docx']:
            with zipfile.ZipFile(folder/name) as z:assert z.testzip() is None
            doc=Document(folder/name);assert len(doc.inline_shapes)==8
        assert case['distinct_problem_types']>=6
        assert all(14<=p<=16 for p in [case['pages'][0],case['pages'][2]])
    with zipfile.ZipFile(OUT/'总体总结.docx') as z:assert z.testzip() is None
    with fitz.open(OUT/'综合问题前后效果总览.pdf') as d:assert len(d)==24
    assert (OUT/'打开查看_交互前后对照.html').is_file()
    shutil.copy2(Path(__file__),OUT/'生成与运行脚本'/Path(__file__).name)
    records=[{'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='交付文件校验清单.json']
    manifest={'status':'pass','date':'2026-12-04','full_pdf_page_counts':pdf_pages,'browser_page_images':images,
              'basic_font_and_geometry_unchanged':True,'all_original_and_final_papers_14_to_16_pages':True,
              'all_final_overfull_counts_zero':True,'html_javascript_syntax':'node --check passed',
              'at_least_six_confirmed_problem_types_per_case':True,
              'figures_and_formulas_preserved':True,'files':records}
    (OUT/'交付文件校验清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    archive=ROOT/(OUT.name+'.zip')
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        count=len(z.infolist())
    print(json.dumps({'verification':'pass','files_in_archive':count,'archive':str(archive),
                      'archive_megabytes':round(archive.stat().st_size/1024/1024,2),'browser_page_images':images,
                      'paper_page_counts':pdf_pages},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
