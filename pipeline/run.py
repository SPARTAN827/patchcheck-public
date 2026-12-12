"""PatchCheck offline reconstruction driver. No downloading or model API calls."""
import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PY = sys.executable


def integrity():
    manifest = json.loads((HERE / 'sha256.json').read_text(encoding='utf-8'))
    for name, expected in manifest.items():
        with (HERE / name).open("rb") as f:
            if file_digest(f, 'sha256').hexdigest() != expected:
                sys.exit("FAIL: pipeline file mismatch: " + name)
    print(f"Verified {len(manifest)} pipeline files.", flush=True)


def run(script, *args, python=PY):
    """Keep venv executables as supplied: resolving symlinks can break imports."""
    env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               TOKENIZERS_PARALLELISM='false', OPENBLAS_NUM_THREADS='1',
               OMP_NUM_THREADS='4', MKL_NUM_THREADS='4')
    env.pop('PYTHONPATH', None)
    print("Running", script, flush=True)
    subprocess.run([python.absolute() if isinstance(python, Path) else python, "-B", "-X", "utf8", HERE / script, *args],
                   env=env, check=True)


def verify(work, reserve):
    original = REPO / 'evaluations/2026-11-03/inputs/queries.json'
    if json.loads((work/'queries.json').read_text(encoding='utf-8')) != json.loads(
            original.read_text(encoding='utf-8')):
        sys.exit('FAIL: queries differ')
    frozen = json.loads((HERE/'retrieval/frozen.json').read_text(encoding='utf-8'))
    with (work/'candidates.jsonl').open('rb') as f:
        if file_digest(f, 'sha256').hexdigest() != frozen['candidate_sha256']:
            sys.exit('FAIL: candidate file differs')
    run('retrieval/run.py', '--verify-only', '--exact', '--output', work/'results')
    run('context.py', '--candidates', work/'candidates.jsonl',
        '--scores', work/'results/all_scores.csv.gz')
    if reserve:
        run('reserve.py', 'verify', '--output', work/'reserve')


def main():
    if sys.version_info < (3, 12) or not __debug__:
        sys.exit("Use CPython 3.12+ without -O.")
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("check", help="Public projections and saved results only.")
    b = modes.add_parser("build", help="New private reconstruction from review files.")
    v = modes.add_parser("verify", help="Validate existing private reconstruction.")
    for p in (b, v):
        p.add_argument("--work", type=Path, required=True, help="Private folder outside repository")
        p.add_argument("--reserve", action="store_true", help="Include the S4 and S7 candidate pools")
    for name in ('archive', 'lid', 'model', 'screen-python', 'rank-python'):
        b.add_argument('--'+name, type=Path, required=True)
    b.add_argument('--all-windows', action='store_true', help='Also audit all 211 source CSVs')
    b.add_argument('--cleaned', type=Path, help='Optional September cleaned file for the reserves')
    news = b.add_mutually_exclusive_group()
    news.add_argument('--captures', nargs='+', type=Path)
    news.add_argument('--tables', nargs=5, type=Path)
    args = parser.parse_args()
    integrity()
    if args.mode == 'check':
        run('upstream/rebuild.py')
        run('../replay/verify.py')
        print('PASS: saved records and projected selection only; no raw inputs or inference.')
        return
    work = args.work.resolve()
    if work.is_relative_to(REPO):
        parser.error('Use a private directory outside this repository.')
    if args.mode == 'build':
        if work.exists():
            parser.error('Choose a new work directory, not an existing file or folder.')
        if args.cleaned and not args.reserve:
            parser.error('--cleaned requires --reserve')
        for path in (args.archive, args.lid, args.model, args.screen_python, args.rank_python,
                     *(args.captures or []), *(args.tables or []), *([args.cleaned] if args.cleaned else [])):
            if not path.exists():
                parser.error('Missing local input or interpreter: '+str(path))
        os.umask(0o077)
        work.mkdir(mode=0o700, parents=True, exist_ok=False)
        source = (['--captures', *args.captures] if args.captures else
                  ['--tables', *args.tables] if args.tables else [])
        run('upstream/rebuild.py', '--output', work/'queries.json', *source)
        queries = json.loads((work/'queries.json').read_text(encoding='utf-8'))
        original = REPO / 'evaluations/2026-11-03/inputs/queries.json'
        if queries != json.loads(original.read_text(encoding='utf-8')):
            sys.exit("Do not use the original ranking inputs: query mismatch.")
        screen = ['--archive', args.archive, '--model', args.lid]
        if args.all_windows:
            run('windows.py', *screen, python=args.screen_python)
        run('screen/rebuild.py', *screen, '--output', work/'candidates.jsonl',
            python=args.screen_python)
        run('retrieval/run.py', '--exact', '--candidates', work/'candidates.jsonl', '--model-path',
            args.model, '--output', work/'results', python=args.rank_python)
        if args.reserve:
            run('reserve.py', 'screen', *screen, '--s1', work/'candidates.jsonl',
                '--output', work/'reserve', *(['--cleaned', args.cleaned] if args.cleaned else []),
                python=args.screen_python)
            run('reserve.py', 'rank', '--model-path', args.model, '--output',
                work/'reserve', python=args.rank_python)
    else:
        run('upstream/rebuild.py')
    verify(work, args.reserve)
    run('../replay/verify.py')
    print(f"PASS: {args.mode} with {'S1/S4/S7' if args.reserve else 'S1'} retrieval checks; "
          "hosted decisions and human references were not regenerated.")


if __name__ == "__main__":
    main()
