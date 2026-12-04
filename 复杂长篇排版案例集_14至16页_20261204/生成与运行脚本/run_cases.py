"""复用既有受控优化流程，保持生产优化器与评分权重不变。"""
from __future__ import annotations
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import argparse
from concurrent.futures import ThreadPoolExecutor

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE))
from content import CASES
from texopt import engine

spec=importlib.util.spec_from_file_location('existing_showcase_runner',ROOT/'workbench/synthetic_showcase/run_showcase.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
R.HERE=HERE
R.OUT=ROOT/'复杂长篇排版案例集_14至16页_20261204'
R.KEYS=list(CASES)
R.DELIVERY_FOLDERS={}

if os.name=='nt':
    # 原环境检查只接受/mnt盘符。本地适配器检查相同真实工具和可写工作区；
    # 编译/感知/动作/评分/内容gate全部继续调用原实现。
    def environment():
        return [] if engine.engine_paths()['xelatex'] and shutil.which('pdfinfo') else ['缺少XeLaTeX或pdfinfo']
    def output_dir(p):
        resolved=Path(p).resolve()
        return [] if resolved.is_relative_to(ROOT.resolve()) else ['输出目录必须位于texopt工作区内']
    engine.check_environment=environment
    engine.check_output_dir=output_dir
    _compile_native=engine.compile_tex
    def native_compile(tex_path,passes=1,timeout=45):
        # 长稿及并行中文字体加载留出时间；沿用引擎自己的有界超时和自动重试。
        return _compile_native(tex_path,passes=passes,timeout=max(timeout,120))
    engine.compile_tex=native_compile

def task(mode,key,extra=None):
    if mode=='baseline':R.baseline(key)
    elif mode=='optimize':R.optimize(key)
    elif mode=='model':R.model_round(key,Path(extra))
    elif mode=='finalize':R.finalize(key)
    elif mode=='request':
        d,src,work=R.paths(key)
        opt=R.Optimizer(str(src/'main.tex'),R.req(),str(work/'after'),resume=True)
        request=opt.emit_request(round_no=1,with_visual=True,visual_dpi=90)
        R.write(work/'request_for_review.json',request)
        R.write(work/'advisory_for_review.json',request['residual_issues'])

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['baseline','optimize','model','finalize','request']);ap.add_argument('key',nargs='?',default='all');ap.add_argument('extra',nargs='?');ap.add_argument('--jobs',type=int,default=1);a=ap.parse_args()
    keys=list(CASES) if a.key=='all' else [a.key]
    if a.jobs>1:
        with ThreadPoolExecutor(max_workers=min(a.jobs,3)) as pool:
            futures=[pool.submit(task,a.mode,k,a.extra) for k in keys]
            for f in futures:f.result()
    else:
        for k in keys:task(a.mode,k,a.extra)
