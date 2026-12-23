"""Aggregate selected offline JSON reports without exposing prompts, answers, or credentials."""
import argparse, json, zipfile, math
from pathlib import Path
from collections import Counter

def number(x):
    return type(x) in (float,int) and x>=0 and math.isfinite(x)
def counts(items,field,allowed):
    return dict(Counter(x.get(field) if x.get(field) in allowed else 'other' for x in items))
def summarize(d):
    out={}
    flags=[]
    if 'cases' in d:
        cases=d['cases']
        ids=[str(x['id']) for x in cases if x.get('id') is not None]
        out['records']=len(cases)
        out['execution']=counts(cases,'status',('complete','completed','failed','not_started','incomplete','pass','error','skipped'))
        if len(set(ids))!=len(cases):flags.append('missing_or_duplicate_id')
        if 'planned_cases' in d and d['planned_cases']!=len(cases):flags.append('case_count_mismatch')
        if any('planned_steps' in x and len(x.get('steps',[]))!=x['planned_steps'] for x in cases):flags.append('step_count_mismatch')
        summary=d.get('summary',{})
        fields=('total','complete_pass','failed','unreviewed_or_incomplete','not_started','customer_turns','model_calls','tool_calls')
        out['reported']={k:summary[k] for k in fields if number(summary.get(k))}
        if summary.get('total',len(cases))!=len(cases):flags.append('summary_total_mismatch')
        if summary.get('unreviewed_or_incomplete'):flags.append('pending_review_or_incomplete')
        if summary.get('failed'):flags.append('recorded_failures')
        if 'complete_pass' not in summary:flags.append('pass_count_unknown')
    elif 'sessions' in d:
        sessions=d['sessions']
        out['sessions']=counts(sessions,'outcome',('passed','failed','incomplete','error','complete'))
        attempts=[x.get('api_attempts_this_run') for x in sessions]
        if sessions and all(number(x) for x in attempts):
            out['attempts_sum']=sum(attempts)
            if number(d.get('api_attempts')) and d['api_attempts']!=sum(attempts):flags.append('attempt_total_mismatch')
        else:flags.append('per_run_attempts_unknown')
        if any(x.get('outcome')!='passed' for x in sessions):flags.append('inspect_nonpassing_sessions')
        if number(d.get('api_attempts')):out['reported_attempts']=d['api_attempts']
    elif 'judgments' in d or 'statuses' in d or 'counts' in d:
        for k in ('total','selected','attempted_calls','not_started','unreviewed','score_denominator','model_calls_recorded'):
            if number(d.get(k)):out[k]=d[k]
        for k in ('judgments','statuses','counts'):
            if isinstance(d.get(k),dict):
                out[k]={a:b for a,b in d[k].items() if a in ('complete','incomplete','not_started','pass','fail','failed','unreviewed','indeterminate') and number(b)}
                if out[k].get('unreviewed'):flags.append('pending_review')
        if d.get('unreviewed'):flags.append('pending_review')
    else:
        return {'review':['unsupported_schema']}
    if d.get('cases')==[] or d.get('sessions')==[]:flags.append('no_records')
    out['review']=sorted(set(flags))
    return out

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',type=Path,help='JSON, directory or ZIP')
    ap.add_argument('members',nargs='*',help='exact relative JSON paths for ZIP or directory')
    args=ap.parse_args()
    root=args.source
    def read(member):
        limit=32*1024**2
        if member is None:
            if root.stat().st_size>limit:raise ValueError()
            return root.read_bytes()
        if not member.lower().endswith('.json'):raise ValueError()
        if root.is_dir():
            path=(root/member).resolve()
            if root.resolve() not in path.parents or path.stat().st_size>limit:raise ValueError()
            return path.read_bytes()
        with zipfile.ZipFile(root) as z:
            if z.namelist().count(member)!=1 or z.getinfo(member).file_size>limit:raise ValueError()
            return z.read(member)
    if not args.members and root.suffix.lower()!='.json':ap.error('Specify JSON member paths')
    results=[]
    for member in args.members or [None]:
        try:results.append(summarize(json.loads(read(member))))
        except Exception as exc:results.append({'review':['input_error',type(exc).__name__]})
    print(json.dumps(results))
    if any(x['review'] for x in results):raise SystemExit(1)
