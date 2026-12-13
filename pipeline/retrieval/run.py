"""Run and check the 60-game retrieval stage. No network or generation calls."""
import argparse
import csv
import gzip
import hashlib
import importlib.metadata
import json
import math
import os
from collections import defaultdict
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
METHODS = ('bm25', 'semantic', 'rrf')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def hash_rows(rows):
    """Hash a stream of JSON arrays; no text or identifier lists in receipts."""
    h = hashlib.sha256()
    for row in rows:
        line = json.dumps(row, separators=(',', ':'), ensure_ascii=False)
        h.update((line + '\n').encode('utf-8'))
    return h.hexdigest()


def read_csv(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def query_hash(queries):
    return hash_rows((q['query_id'], str(q['appid']), q['quote']) for q in queries)


def preflight(model, candidates, frozen):
    require(sys.version_info[:2] == (3, 12), 'Use CPython 3.12 for the frozen environment')
    require(model.name == frozen['revision'], 'Model directory must be named with the revision')
    actual = {p.relative_to(model).as_posix() for p in model.rglob('*') if p.is_file()}
    require(actual == set(frozen['model_files_sha256']), 'Expected only the 12 pinned model files')
    for name, h in frozen['model_files_sha256'].items():
        require(sha(model / name) == h, 'Wrong model file: ' + name)
    for pkg, ver in frozen['packages'].items():
        require(importlib.metadata.version(pkg) == ver, 'Expected ' + pkg + '==' + ver)
    require(sha(candidates) == frozen['candidate_sha256'], 'Candidate JSONL differs from the recorded input')


def inspect_results(results, queries, published):
    """Check every rank and RRF value before comparing aggregate fingerprints."""
    apps = {q['query_id']: str(q['appid']) for q in queries}
    require(len(apps) == len(queries) == len(set(apps.values())) == 60, 'Unexpected study size')
    groups = defaultdict(list)
    for row in read_csv(results / 'all_scores.csv.gz'):
        qid, method = row['query_id'], row['method']
        require(row['appid'] == apps.get(qid) and method in METHODS, 'Unknown query or method')
        score = float(row['score'])
        require(math.isfinite(score), 'Nonfinite score')
        groups[qid, method].append((int(row['rank']), row['record_id'], score))

    top = {}
    universe = set()
    prefix = []
    for qid in sorted(apps):
        ranks = {}
        for method in METHODS:
            items = sorted(groups[qid, method])
            offsets = {rid: rank for rank, rid, _ in items}
            require(len(items) == len(offsets) >= 20, 'Duplicate IDs or short list')
            require(all(r == i for i, (r, _, _) in enumerate(items, 1)), 'Noncontiguous ranks')
            require(sorted(items, key=lambda t: (-t[2], t[1])) == items, 'Sort or tie-break error')
            ranks[method] = offsets
            for rank, rid, score in items[:10]:
                top[qid, method, rank] = (rid, score)
        require(ranks['bm25'].keys() == ranks['semantic'].keys() == ranks['rrf'].keys(),
                'Methods scored different records')
        for rank, rid, score in groups[qid, 'rrf']:
            rrf = sum(1 / (60 + ranks[m][rid]) for m in ('bm25', 'semantic'))
            require(abs(score - rrf) < 1e-15, 'RRF recomputation failed')
            universe.add((qid, rid))
            if rank <= 50:
                prefix.append((qid, rank, rid))

    require(len(universe) == 39944 and len(top) == 1800 and len(prefix) == 2899,
            'Unexpected candidate, top-ten or prefix size')
    expected = {(r['query_id'], r['method'], int(r['rank'])): r['record_id']
                for r in published if r['method'] in METHODS}
    require(len(expected) == 1800, 'Bad published rankings')
    displayed = list(read_csv(results / 'ranked_top10.csv'))
    from_file = {(r['query_id'], r['method'], int(r['rank'])): (r['record_id'], float(r['score']))
                 for r in displayed}
    require(len(displayed) == 1800 and top == from_file, 'Top-ten file differs from full results')
    matches = {m: sum(expected.get(key) == top[key][0] for key in top if key[1] == m)
               for m in METHODS}

    covered = set()
    chunks = 0
    for row in read_csv(results / 'chunk_coverage.csv'):
        n, count, total, start, end = (int(row[k]) for k in
            ('tokens', 'chunks', 'covered_tokens', 'winner_start', 'winner_end'))
        key = (row['query_id'], row['record_id'])
        require(key not in covered, 'Duplicate chunk entry')
        covered.add(key)
        require(total == n and count == 1 + math.ceil(max(0, n - 254) / 222),
                'Window or coverage mismatch')
        require(start % 222 == 0 and start // 222 < count and end == min(start + 254, n),
                'Invalid winning window')
        chunks += count
    require(covered == universe and chunks == 47176, 'Token coverage or chunk count differs')

    def ordered(method, include_score):
        for qid in sorted(apps):
            for rank, rid, score in sorted(groups[qid, method]):
                yield (qid, rank, rid, score.hex()) if include_score else (qid, rank, rid)

    return {
        'candidate_pairs': len(universe), 'coverage_chunks': chunks,
        'score_rows': sum(map(len, groups.values())), 'top_matches': matches,
        'candidate_ids': hash_rows(sorted(universe)),
        'prefix_ids': hash_rows(sorted(prefix)),
        'ranks': {m: hash_rows(ordered(m, False)) for m in METHODS},
        'scores': {m: hash_rows(ordered(m, True)) for m in METHODS}
    }


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('--repo-root', type=Path, default=HERE.parents[1])
    a.add_argument('--candidates', type=Path)
    a.add_argument('--model-path', type=Path)
    a.add_argument('--output', type=Path, required=True, help='Retrieval result directory')
    a.add_argument('--exact', action='store_true', help='Require every rank and score')
    a.add_argument('--verify-only', action='store_true', help='Read an existing output without inference')
    args = a.parse_args()
    ev = args.repo_root / 'evaluations/2026-11-03'
    runner = ev / 'source/retrieval-run.py'
    query_file = ev / 'inputs/queries.json'
    queries = load(query_file)
    frozen = load(HERE / 'frozen.json')
    require(query_hash(queries) == frozen['query_sha256'], 'Query IDs, AppIDs, quotes or order changed')
    if not args.verify_only:
        if args.candidates is None or args.model_path is None:
            a.error('Scoring requires --model-path and --candidates')
        require(not args.output.exists(), 'Choose a new output directory')
        require(sha(runner) == frozen['script_sha256'], 'Runner digest mismatch; use original LF bytes')
        preflight(args.model_path, args.candidates, frozen)
        env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                   TOKENIZERS_PARALLELISM='false', OMP_NUM_THREADS='4',
                   OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='4')
        subprocess.run([sys.executable, '-E', '-B', '-X', 'utf8', str(runner),
                        '--queries', str(query_file), '--candidates', str(args.candidates),
                        '--output', str(args.output), '--model-path', str(args.model_path),
                        '--threads', '4', '--batch-size', '64'], check=True, env=env)

    actual = inspect_results(args.output, queries, load(ev / 'inputs/method-rankings.json'))
    baseline = frozen['historical']
    report = {
        'queries': len(queries), 'candidate_pairs': actual['candidate_pairs'],
        'score_rows': actual['score_rows'], 'chunks': actual['coverage_chunks'],
        'published_top_ten_matches_out_of_600_each': actual['top_matches'],
        'candidate_ids_match': actual['candidate_ids'] == baseline['candidate_ids'],
        'ordered_filter_input_2899_match': actual['prefix_ids'] == baseline['prefix_ids'],
        'full_rank_orders_match': {m: actual['ranks'][m] == baseline['ranks'][m] for m in METHODS},
        'full_score_values_match': {m: actual['scores'][m] == baseline['scores'][m] for m in METHODS},
    }
    print(json.dumps(report, indent=2))
    require(report['candidate_ids_match'] and report['ordered_filter_input_2899_match']
            and all(v == 600 for v in actual['top_matches'].values()),
            'Displayed or filter input records differ. Do not attach historical predictions.')
    if args.exact:
        require(all(report['full_rank_orders_match'].values()), 'One or more complete rankings differ')
        require(all(report['full_score_values_match'].values()), 'One or more score values differ')
    if not all(report['full_rank_orders_match'].values()):
        print('WARNING: one or more full rankings differ outside the checked decisions.')
    if not all(report['full_score_values_match'].values()):
        print('WARNING: floating-point scores differ from the historical run.')
    print('PASS: all 1,800 displayed positions and 2,899 ordered filter input positions match.')


if __name__ == '__main__':
    main()
