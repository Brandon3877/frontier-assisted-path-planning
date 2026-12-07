"""Portable, fail-fast entry point for the eleven article assessments (MIT)."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import importlib.metadata as metadata
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import uuid

ROOT=Path(__file__).resolve().parent
VENDOR=ROOT/'vendor/PathPlanning'

def read(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def save(path,value): Path(path).write_text(json.dumps(value,indent=2),encoding='utf-8')
def require(condition,message):
    if not condition: raise RuntimeError(message)
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def environment():
    packages={}
    for line in (ROOT/'requirements.txt').read_text().splitlines():
        if not line or line.startswith('#'): continue
        name,expected=line.split('==')
        try: installed=metadata.version(name)
        except metadata.PackageNotFoundError: installed=None
        packages[name]={'expected':expected,'installed':installed,'matches':installed==expected}
    windows={}
    if sys.platform=='win32':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\Windows NT\CurrentVersion') as key:
                for name in ('DisplayVersion','CurrentBuild','UBR'):
                    windows[name]=winreg.QueryValueEx(key,name)[0]
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
                windows['cpu_model']=winreg.QueryValueEx(key,'ProcessorNameString')[0].strip()
        except OSError: pass
    return dict(recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),windows_release=windows,
                python=platform.python_version(),implementation=platform.python_implementation(),
                platform=platform.platform(),architecture=platform.machine(),processor=platform.processor(),
                logical_processors=os.cpu_count(),packages=packages,
                thread_controls={k:os.environ.get(k) for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')},
                timing_conditions='Power, background workload and thermal conditions are not controlled by this utility.')

def check_environment():
    info=environment(); print(json.dumps(info,indent=2),flush=True)
    require(sys.version_info>=(3,10),'Python 3.10 or later is required; 3.10.11 is the tested reference.')
    require(not sys.flags.optimize,'Do not use python -O: experiment assertions must remain enabled.')
    require(all(p['installed'] for p in info['packages'].values()),'Missing dependencies. Install requirements.txt in your virtual environment.')
    if not all(p['matches'] for p in info['packages'].values()):
        print('WARNING: dependency versions differ from this release. Differences will be recorded; deterministic checks still apply.',flush=True)
    if platform.python_version()!='3.10.11':
        print('NOTE: this release was verified with Python 3.10.11; this interpreter is a different version.',flush=True)
    return info

def verify_bundle():
    path=ROOT/'SHA256SUMS.json'
    require(path.exists(),'SHA256SUMS.json is missing; this is not a sealed release.')
    hashes=read(path)
    for name,expected in hashes.items():
        p=ROOT/name
        require(p.is_file() and sha(p)==expected,f'Bundle checksum mismatch: {name}')
    print(f'PASS: verified {len(hashes)} shipped files. New runs and virtual environments are not part of these checksums.')

def verify_records():
    """Audit shipped measurements, independent of source hashes altered for portability."""
    a=ROOT/'Assessment_10'
    rows=read(a/'case_results.json'); raw=read(a/'raw_runs.json'); summ=read(a/'summary.json'); manifest=read(a/'manifest.json')
    indexed={(r['case'],r['policy'],r['mode']):r for r in rows}
    times={key:[] for key in indexed}
    for r in raw:
        key=(r['case'],r['policy'],r['mode']); target=indexed[key]
        work={k:v for k,v in r['metrics'].items() if not k.endswith('_ms')}
        require(work==target['work'],f'Archived raw-counter mismatch: {key}')
        require(r['cost_m']==target['cost_m'],f'Archived cost mismatch: {key}')
        times[key].append(r['metrics']['search_ms'])
    for key,values in times.items():
        require(len(values)==manifest['repetitions'] and statistics.median(values)==indexed[key]['median_search_ms'],f'Archived median mismatch: {key}')
    for agg in summ['aggregates']:
        selected=[r for r in rows if r['policy']==agg['policy'] and r['mode']==agg['mode'] and r['reachable']==agg['reachable'] and (agg['group']=='all' or r['group']==agg['group'])]
        require(sum(r['median_search_ms'] for r in selected)==agg['sum_median_ms'],'Archived aggregate timing mismatch')
        for field in ('expansions','geometry_checks','frontier_bound_checks','frontier_distance_pairs'):
            require(sum(r['work'][field] for r in selected)==agg[field],f'Archived aggregate mismatch: {field}')
    require(len(raw)==4032 and len(manifest['cases'])==72,'Unexpected primary evaluation size')
    d=ROOT/'Assessment_11'; ds=read(d/'summary.json'); dr=read(d/'case_diagnostics.json'); events=read(d/'frontier_events.json')
    for row in dr:
        nb,nf,ne=(row[k] for k in ('baseline_expansions','fixed32_expansions','earliest_stop_expansion'))
        successes=[e['expansion'] for e in events[row['case']]['events'] if e['frontier_permits'] and e['expansion']<nb]
        require(ne==(min(successes) if successes else nb),'Archived earliest-event mismatch')
        require((nb-ne,nb-nf,nf-ne)==tuple(row[k] for k in ('potential_expansions_saved','captured_expansions','missed_expansions')),'Archived diagnostic arithmetic mismatch')
    for agg in ds['aggregates']:
        selected=[r for r in dr if r['mode']=='on_demand_checks' and r['reachable'] and (agg['group']=='all' or r['group']==agg['group'])]
        for field in ('baseline_expansions','fixed32_expansions','earliest_stop_expansion','potential_expansions_saved','captured_expansions','missed_expansions','potential_geometry_saved','captured_geometry_saved'):
            require(sum(r[field] for r in selected)==agg[field],f'Archived diagnostic total mismatch: {field}')
    totals=next(x for x in ds['aggregates'] if x['group']=='all')
    require([totals[k] for k in ('potential_expansions_saved','captured_expansions','missed_expansions')]==[971,821,150],'Unexpected diagnostic evidence')
    print('PASS: 4,032 archived primary runs, 576 primary case-policy-mode records, 224 diagnostic records, and earliest-stop event arithmetic reconciled.')

def fresh_output(name,value):
    p=Path(value).expanduser().resolve() if value else ROOT/'runs'/(dt.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+name+'_'+uuid.uuid4().hex[:6])
    for protected in [VENDOR,ROOT/'provenance']+[ROOT/f'Assessment_{i:02d}' for i in range(1,12)]:
        require(not p.is_relative_to(protected),'Do not place fresh outputs inside shipped reference/source directories.')
    require(not p.exists() or p.is_dir() and not any(p.iterdir()),f'Output must be new or empty: {p}')
    p.mkdir(parents=True,exist_ok=True)
    return p

def launch(folder,args,log_path,echo=True):
    cmd=[sys.executable,'-B',*map(str,args)]
    env=os.environ.copy(); env.update(MPLBACKEND='Agg',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
    print(f'\nRunning {folder.name}: {" ".join(map(str,args))}',flush=True)
    with log_path.open('w',encoding='utf-8') as log:
        proc=subprocess.Popen(cmd,cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
        try:
            for line in proc.stdout:
                log.write(line);log.flush()
                if echo: print(line,end='',flush=True)
            code=proc.wait()
        except BaseException:
            proc.terminate();proc.wait();raise
    require(code==0,f'Step failed with exit {code}; see {log_path}')

def test_assessment(number,out):
    folder=ROOT/f'Assessment_{number:02d}'
    tests=sorted(p.stem for p in folder.glob('test_*.py'))
    if tests: launch(folder,['-m','unittest','-v',*tests],out/f'tests_{number:02d}.log')
    else: print(f'Assessment {number:02d}: no separate test modules; demonstrations are checked by run 1.')

def deterministic_check(number,out):
    source=ROOT/f'Assessment_{number:02d}'
    if number in range(3,11):
        expected=read(source/'case_results.json');actual=read(out/'case_results.json')
        label='policy' if 'policy' in expected[0] else 'method'
        key=lambda r:(r['case'],r[label],r['mode'],r.get('order'))
        old={key(r):r for r in expected}; new={key(r):r for r in actual}
        require(old.keys()==new.keys(),f'Assessment {number}: case/policy/mode set changed')
        for k,r in new.items():
            require(r['work']==old[k]['work'],f'Assessment {number}: deterministic counters changed: {k}')
            cost='cost_m' if 'cost_m' in r else 'optimal_grid_cost_m'
            require(r[cost]==old[k][cost],f'Assessment {number}: cost changed: {k}')
        path_file=source/'paths_and_splines.json'
        if path_file.exists() and (out/path_file.name).exists():
            # Coordinates, analytic curves and validation must reproduce on the pinned environment.
            require(read(path_file)==read(out/path_file.name),f'Assessment {number}: saved path/curve catalog changed')
        save(out/'bundle_comparison.json',dict(assessment=number,records=len(old),work_and_costs_match=True,timings_compared=False))
        print(f'PASS: Assessment {number:02d} matches {len(old)} archived deterministic records; timings are allowed to differ.')
    elif number==11:
        for name in ('case_diagnostics.json','frontier_events.json','paths_and_splines.json','summary.json'):
            require(read(source/name)==read(out/name),f'Diagnostic deterministic mismatch: {name}')
        save(out/'bundle_comparison.json',dict(assessment=11,diagnostic_records=224,all_deterministic_outputs_match=True,timings_compared=False))
        print('PASS: diagnostic cases, all events, path catalogs and summary match the archived evidence.')

def fresh_report(number,out):
    """Do not reuse fixed historical timing interpretations for a new measurement."""
    rows=read(out/'case_results.json');manifest=read(out/'manifest.json')
    repetitions=manifest.get('repetitions',manifest.get('measured_repetitions'))
    require(isinstance(repetitions,int) and repetitions>0,'Missing measured repetition count.')
    label='policy' if 'policy' in rows[0] else 'method'
    variants=list(dict.fromkeys((r[label],r.get('order')) for r in rows))
    groups=['all']+list(dict.fromkeys(r['group'] for r in rows if 'group' in r and r['group']!='all'))
    lines=[f'# Assessment {number:02d} reproduction results','',
           f'Generated from this run on {dt.datetime.now(dt.timezone.utc).isoformat()}.',
           f'Measured repetitions per case/configuration/mode: {repetitions}.',
           'The saved JSON records are authoritative. Times below are sums of per-query medians in milliseconds, not end-to-end application time.',
           'This is a new measurement of fixed inputs; the cases are not newly unseen evaluation data. Original interpretations and historical timing values remain in the shipped assessment report.','']
    if repetitions!=7:
        lines+=['**Smoke reproduction:** this run does not use the article\'s seven-repetition timing protocol. Do not interpret its timing values as a replication of that protocol.','']
    for group in groups:
        lines += [f'## {group}','', '| Configuration | Outcome | Queries | Mode | Expansions | Geometry checks | Sum of median ms |',
                  '|---|---|---:|---|---:|---:|---:|']
        for reachable in (True,False):
            for variant,order in variants:
                for mode in ('on_demand_checks','cached_connections'):
                    chosen=[r for r in rows if r[label]==variant and r.get('order')==order and r['reachable']==reachable and r['mode']==mode and (group=='all' or r.get('group')==group)]
                    if not chosen: continue
                    name=variant+('/'+order if order else '')
                    lines.append(f'| {name} | {"reachable" if reachable else "no route"} | {len(chosen)} | {mode} | {sum(r["work"]["expansions"] for r in chosen):,} | {sum(r["work"]["geometry_checks"] for r in chosen):,} | {sum(r["median_search_ms"] for r in chosen):.3f} |')
        lines.append('')
    lines += ['## Interpretation boundaries','',
              'Cost and work counters are checked against the bundled reference records. Wall-clock differences are expected and are not used as exact equality checks. Repeated timing measurements do not increase the number of independent scenarios. Figures generated in this output directory use this run\'s measurements.','',
              'See `bundle_comparison.json` for deterministic compatibility and the test/audit logs for verification. Source fingerprints in this run\'s manifest identify the portable code actually executed. Preparation, curve validation and plotting are outside comparative search timing.','']
    (out/'Experiment_report.md').write_text('\n'.join(lines),encoding='utf-8')

def run_assessment(number,destination,repetitions):
    source=ROOT/f'Assessment_{number:02d}';out=destination/f'Assessment_{number:02d}'
    out.mkdir();test_assessment(number,out)
    if number==1:
        for native,filename in [('Search_based_Planning/Search_2D/Astar.py','native_astar.png'),('Search_based_Planning/Search_2D/Bidirectional_a_star.py','native_bidirectional.png'),('CurvesGenerator/bspline_curve.py','native_bspline.png')]:
            launch(source,['run_native_demo.py',VENDOR/native,out/filename],out/(filename+'.log'))
        launch(source,['assess.py','--repo',VENDOR,'--out',out],out/'assessment.log')
    elif number==2:
        launch(source,['run_experiment.py','--repo',VENDOR,'--config',source/'robot_config.json','--out',out],out/'assessment.log')
    elif number==11:
        launch(source,['run_diagnostic.py','--out',out],out/'diagnostic.log')
        launch(source,['audit_results.py',out],out/'audit.log')
        launch(source,['write_report.py',out],out/'report.log')
        deterministic_check(number,out)
    else:
        if number==10:
            launch(source,['check_regression.py',out/'regression_verification.json'],out/'regression.log')
        launch(source,['run_comparison.py','--out',out,'--repetitions',repetitions],out/'comparison.log')
        if number==5: launch(source,['finalize_results.py',out],out/'reconciliation.log')
        if number in (9,10): launch(source,['audit_results.py',out],out/'audit.log')
        if number==9: launch(source,['diagnose_routes.py',out],out/'routes.log')
        args=['write_report.py','--out',out] if number==3 else ['write_report.py',out]
        launch(source,args,out/'report.log',echo=False)
        deterministic_check(number,out)
        fresh_report(number,out)
        if number==10: launch(source,['run_demo.py','--out',out/'demo'],out/'demo.log')
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    for name in ('check','verify','verify-records'): subs.add_parser(name)
    test=subs.add_parser('test',help='Run isolated test suites');test.add_argument('--assessment',type=int,choices=range(1,12));test.add_argument('--out')
    demo=subs.add_parser('demo');demo.add_argument('--out')
    figures=subs.add_parser('figures',help='Regenerate Results figures from the archived evidence');figures.add_argument('--out')
    run=subs.add_parser('run',help='Reproduce one assessment, main/diagnostic/paper, or all')
    run.add_argument('target',choices=['main','diagnostic','paper','all']+[str(i) for i in range(1,12)])
    run.add_argument('--repetitions',type=int,default=7);run.add_argument('--out')
    args=parser.parse_args()
    require(not sys.flags.optimize,'Run without -O; assertions in the assessment code must remain enabled.')
    if args.command=='verify': verify_bundle();return
    if args.command=='verify-records': verify_records();return
    if args.command=='check': check_environment();return
    info=check_environment()
    if args.command=='run': require(args.repetitions>0,'Repetitions must be positive.')
    out=fresh_output(args.command,args.out)
    run_record=dict(status='running',environment=info,request=vars(args),completed_assessments=[])
    save(out/'run_metadata.json',run_record)
    try:
        if args.command=='test':
            for i in ([args.assessment] if args.assessment else range(1,12)): test_assessment(i,out)
            launch(ROOT,['-m','unittest','-v','test_bundle'],out/'tests_bundle.log')
        elif args.command=='demo':
            launch(ROOT/'Assessment_10',['run_demo.py','--out',out/'demo'],out/'demo.log')
        elif args.command=='figures':
            launch(ROOT,['make_paper_figures.py','--out',out/'figures'],out/'figures.log')
        else:
            targets={'main':[10],'diagnostic':[11],'paper':[10,11],'all':list(range(1,12))}
            selected=targets.get(args.target) or [int(args.target)]
            for i in selected:
                run_assessment(i,out,args.repetitions)
                run_record['completed_assessments'].append(i);save(out/'run_metadata.json',run_record)
            if 10 in selected and 11 in selected:
                launch(ROOT,['make_paper_figures.py','--evaluation',out/'Assessment_10','--diagnostic',out/'Assessment_11','--out',out/'paper_figures'],out/'paper_figures.log')
        run_record['status']='passed'
    except BaseException as exc:
        run_record['status']='failed';run_record['error']=str(exc);raise
    finally:
        run_record['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
        save(out/'run_metadata.json',run_record)
    print(f'\nCOMPLETE. Fresh outputs: {out}',flush=True)

if __name__=='__main__':
    try: main()
    except (RuntimeError,ValueError,OSError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr);sys.exit(1)
