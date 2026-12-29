"""Run with Python 3.10+ from the repository root. Standard library only."""
import json
from pathlib import Path
from statistics import median

def audit(name, row):
    case, mode, seed = name.split('-')
    raw, summary, pre = row["measurement"], row["summary"], row["preload"]
    assert summary["name"] == name and summary["topology"] == mode
    assert raw["query_dur"] == 120 and abs(raw["query_start"] - raw["burst_start"] - 60) < .001
    for data, target in [(raw,270000000),(pre,200000000)]:
        assert target <= data["backlog"]["acked_bytes"] == data["backlog"]["bytes"]
        assert all(200 <= x["code"] < 300 for x in data["pushes"])
    qs = raw["queries"] or []
    assert len(qs) == (0 if case == 'UP' else 30)
    failed = sum(x["code"] != 200 for x in qs)
    assert failed == summary['queries_failed'] and not summary["discarded_samples"]
    if name == 'UR15-d3-4':
        assert failed == 29 and sum(x['code']==0 for x in qs)==29
        assert sorted(summary['state']) == ['/qr1 oom=true running=false','/qr2 oom=true running=false']
    else:
        assert failed == 0 and not summary["state"]
    v = summary["verify"]
    assert v["sent"] == v["found"] == sum(raw["ids"].values())
    assert not any(v[k] for k in ["missing","unknown_ids","same_id_other_timestamp","read_errors"])
    pushes = sorted(x["ms"] for x in raw["pushes"] if raw["query_start"] <= x["t"] < raw["query_start"]+120)
    w = summary["window"]
    assert len(pushes) == w["pushes"] > 0
    p50,p95,p99 = [round(pushes[int(len(pushes)*p)],1) for p in (.5,.95,.99)]
    assert (p50,p99) == (w["push_p50"],w["push_p99"])
    return [p50,p95,p99,w["rss_total_peak_mb"],v["found"],len(qs),len(pushes),failed]

if __name__ == '__main__':
    results = {}
    for file in sorted(Path('data').glob('*.json')):
        for name,row in json.loads(file.read_text()).items():
            assert name not in results
            results[name] = audit(name,row)
    print('case mode seed | p50 p95 p99 (ms), peak RSS (MB), IDs, queries, pushes, failed queries')
    for name in sorted(results):
        print(name,*results[name])
    print('Total IDs',sum(x[4] for x in results.values()))
    for mode in ['m3','d3']:
        for case in ['UP','UH15','UR15']:
            seeds = [s for s in (2,3,4) if results[f'{case}-{mode}-{s}'][-1]==0]
            rows = [results[f'{case}-{mode}-{s}'] for s in seeds]
            diffs = [round(r[2]-results[f'UP-{mode}-{s}'][2],1) for s,r in zip(seeds,rows)]
            print(mode,case,'medians',*[median(x) for x in list(zip(*rows))[:4]],'paired p99 deltas',diffs,'median',median(diffs))
    assert len(results)==18
