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
R.OUT=ROOT/'长篇综合排版案例集_20261204'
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
        return _compile_native(tex_path,passes=passes,timeout=max(timeout,90))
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
    elif mode=='rebranch':
        # 默认step=12在单栏稿的既有编号上留下41pt溢出；无法对已经分段的
        # 短片段重复应用动作。归档原规则分支，从同一冻结原稿以step=4重放。
        d,src,work=R.paths(key)
        archive=work/'rule_pilot_after'
        assert not archive.exists() and (work/'after').resolve().is_relative_to(HERE)
        (work/'after').rename(archive)
        shutil.copytree(work/'before',work/'after')
        opt=R.Optimizer(str(src/'main.tex'),R.req(),str(work/'after'),resume=True)
        doc=R.read(Path(extra))
        outcome=opt.apply_proposals(R.proposal.parse_proposals(doc)['items'])
        assert outcome['applied'],outcome
        result=opt.run()
        assert result['status']!='FAILED',result
        per=R.P.perceive(str(work/'after/main.tex'),R.req())
        data=R.snap(per,R.original(key));data.update({'result':result,'records':opt.records,'outcome':outcome})
        R.write(work/'latest_model.json',data)
        R.write(work/'model_round0.json',{'proposals':doc,'outcome':outcome,'subsequent_rule_result':result})
        R.write(work/'model_restart.json',{'reason':'默认step=12断词仍留下41.21144pt溢出；当前动作不再匹配分段后的短片段。归档初次规则分支，从相同冻结原稿先执行step=4白名单提案，再重放规则闭环。',
            'original_source_changed':False,'old_rule_output_archived':'rule_pilot_after','direct_body_rewrite':False,'final_branch_records_only':True})
        opt.emit_request(round_no=1,with_visual=True,visual_dpi=90)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['baseline','optimize','model','finalize','request','rebranch']);ap.add_argument('key',nargs='?',default='all');ap.add_argument('extra',nargs='?');ap.add_argument('--jobs',type=int,default=1);a=ap.parse_args()
    keys=list(CASES) if a.key=='all' else [a.key]
    if a.jobs>1:
        with ThreadPoolExecutor(max_workers=min(a.jobs,3)) as pool:
            futures=[pool.submit(task,a.mode,k,a.extra) for k in keys]
            for f in futures:f.result()
    else:
        for k in keys:task(a.mode,k,a.extra)
