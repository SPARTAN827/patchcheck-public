"""Reconstruct S4/S7 from frozen queries and Mendeley members; no reviewer keys."""
from pathlib import Path
import argparse
import csv
import gzip
import hashlib
import json
import locale
import os
import subprocess
import sys
from contextlib import nullcontext
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "screen"))
import rebuild as s

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(p):
    return json.loads(p.read_text(encoding="utf-8"))

def signature(rows):
    return sha(json.dumps(sorted(rows), separators=(',', ':')).encode())

def screen(args, studies):
    import fasttext
    locale.setlocale(locale.LC_TIME, 'C')
    csv.field_size_limit(20_000_000)
    s.check(sha(args.model.read_bytes()) == s.MODEL_SHA, "wrong language model")
    model = fasttext.load_model(str(args.model))
    s.check(sha(args.s1.read_bytes()) == s.EXPECTED_SHA, "wrong S1 corpus")
    with args.s1.open(encoding="utf-8") as f:
        previous = {json.loads(line)["text_sha256"] for line in f}
    if args.cleaned:
        with args.cleaned.open("rb") as f:
            s.check(hashlib.file_digest(f, "sha256").hexdigest() ==
                    "d1b20f98f3dad997f3774065176ef78fd5ec1923c095ccbf23128cb4faee8727", "September file hash")
        with args.cleaned.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                previous.update(sha(r[k].encode()) for k in ("text_original", "text_clean") if r[k])
        print("Comparing exclusions to the supplied earlier cleaned corpus.")
    else:
        print("Using frozen prior-corpus exclusions; no independent September corpus check.")
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    with (nullcontext(None) if args.archive.is_dir() else ZipFile(args.archive)) as zf:
        for name, spec in studies.items():
            used, kept, prior, across = set(), [], 0, 0
            for game in spec["games"]:
                member = game["member"]
                data = s.member_bytes(args.archive, zf, member, game["member_bytes"], game["member_sha256"])
                pool, _ = s.screen(data, model, game["query"], member, game, game)
                excluded = set(game["prior_exclusions"])
                matches = {i for i, row in enumerate(pool, 1) if row['text_sha256'] in previous}
                s.check(matches == excluded if args.cleaned else matches <= excluded, "history overlap")
                for i, row in enumerate(pool, 1):
                    if i in excluded:
                        prior += 1
                    elif name == "S7" and row["text_sha256"] in used:
                        across += 1
                    else:
                        used.add(row["text_sha256"])
                        kept.append(row)
            previous.update(used)
            kept.sort(key=lambda x: (x['query_id'], x['record_id']))
            content = b''.join((json.dumps(r, ensure_ascii=False) + '\n').encode() for r in kept)
            s.check(sha(content) == spec['candidate_sha256'], name + " candidate file")
            dest = args.output / name
            dest.mkdir(mode=0o700)
            (dest / 'candidates.jsonl').write_bytes(content)
            (dest / 'queries.json').write_text(json.dumps([r['query'] for r in spec['games']]), encoding='utf-8')
            print(f'{name}: removed {prior} historical and {across} across games; {len(kept)} retained.')

def verify(dest, spec):
    scores = gzip.decompress((dest / 'results/all_scores.csv.gz').read_bytes())
    rr = list(csv.DictReader(scores.decode().splitlines()))
    order = [(r['query_id'], r['method'], int(r['rank']), r['record_id']) for r in rr]
    top = [(q, k, row) for q, method, k, row in order if method == 'rrf' and k <= 5]
    s.check(signature(top) == spec['top_five_sha256'], dest.name + " top five")
    s.check(signature(order) == spec['rank_sha256'], dest.name + " ranks")
    s.check(sha(scores) == spec["scores_sha256"], dest.name + " scores differ")
    print(f'{dest.name}: {len(top)} top-five IDs and {len(rr)} ranks match; '
          f'identical score CSV: {sha(scores) == spec["scores_sha256"]}', flush=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='step', required=True)
    a = sub.add_parser("screen")
    for key in ['archive', 'model', 's1']:
        a.add_argument('--'+key, type=Path, required=True)
    a.add_argument('--cleaned', type=Path, help="Optional September analysis_english.csv")
    b = sub.add_parser("rank")
    b.add_argument("--model-path", type=Path, required=True)
    c = sub.add_parser("verify")
    for step in (a, b, c):
        step.add_argument("--output", type=Path, required=True, help="Private reserve work directory")
    args = p.parse_args()
    studies = load(HERE / 'reserve.json')
    if args.step == 'screen':
        return screen(args, studies)
    runner = HERE.parent / "evaluations/2026-11-03/source/retrieval-run.py"
    if args.step == "rank":
        frozen = load(HERE/'retrieval/frozen.json')
        s.check(sha(runner.read_bytes()) == frozen['script_sha256'], 'ranker')
        s.check(args.model_path.name == frozen['revision'], 'model revision')
        files = {p.relative_to(args.model_path).as_posix() for p in args.model_path.rglob('*') if p.is_file()}
        s.check(files == set(frozen['model_files_sha256']), 'expected twelve pinned model files')
        for key, digest in frozen['model_files_sha256'].items():
            with (args.model_path/key).open('rb') as f:
                s.check(hashlib.file_digest(f, 'sha256').hexdigest() == digest, 'model file ' + key)
    for name, spec in studies.items():
        dest = args.output / name
        s.check(sha((dest/'candidates.jsonl').read_bytes()) == spec['candidate_sha256'], name+' candidates')
        s.check(load(dest/'queries.json') == [g['query'] for g in spec['games']], name+' queries')
        if args.step == "rank":
            subprocess.run([sys.executable, '-B', '-X', 'utf8', runner, '--model-path', args.model_path,
                            '--queries', dest/'queries.json', '--candidates', dest/'candidates.jsonl',
                            '--output', dest/'results', '--threads', '4'], check=True,
                           env=dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                                    TOKENIZERS_PARALLELISM='false'))
        verify(dest, spec)

if __name__ == '__main__':
    main()
