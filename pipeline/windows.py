"""Optional raw audit over all 211 review files, including held games."""
import argparse
import csv
from collections import defaultdict
from contextlib import nullcontext
from datetime import date, datetime
import hashlib
import io
from itertools import batched
import json
import locale
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "screen"))
from rebuild import check, member_bytes, MODEL_SHA, by_game


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as file:
        yield from csv.DictReader(file)


def main():
    import fasttext
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--model', type=Path, required=True)
    args = parser.parse_args()
    locale.setlocale(locale.LC_TIME, 'C')
    csv.field_size_limit(20_000_000)
    with args.model.open('rb') as f:
        check(hashlib.file_digest(f, "sha256").hexdigest() == MODEL_SHA, "model hash")
    engine = fasttext.load_model(str(args.model))
    members = by_game(HERE / 'frame-members.csv')
    ledger = by_game(HERE.parent / 'replay/s1-frame/screening.csv')
    check(len(members) == 211 and set(members) == set(ledger), "frame")
    gates = {r['fix_id']: int(r['window_count']) for r in rows(HERE/'upstream/gates.csv')}
    windows = defaultdict(list)
    for r in rows(HERE/'upstream/spans.csv'):
        if r['fix_id'] in gates:
            windows[r['appid']].append((r['fix_id'], date.fromisoformat(r['timestamp'][:10])))
    result = {}
    raw = english = 0
    with (nullcontext(None) if args.archive.is_dir() else ZipFile(args.archive)) as zf:
        for idx, (appid, meta) in enumerate(members.items(), 1):
            expected = ledger[appid]
            data = member_bytes(args.archive, zf, meta['member'],
                                int(expected['member_bytes']), meta['member_sha256'])
            reader = csv.DictReader(io.TextIOWrapper(io.BytesIO(data), encoding='utf-8-sig', newline=''))
            observed = {key: set() for key, start in windows[appid]}
            n = en = 0
            last = date.min
            for batch in batched(reader, 512):
                labels, scores = engine.predict([' '.join(row['review'].splitlines()) or ' '
                                                 for row in batch], k=1)
                for row, label, score in zip(batch, labels, scores, strict=True):
                    n += 1
                    day = datetime.strptime(row['post_date'], "%B %d, %Y").date()
                    last = max(day, last)
                    text = row['review']
                    if not text.strip() or label[0] != '__label__en' or float(score[0]) < 0.8:
                        continue
                    en += 1
                    for key, start in windows[appid]:
                        if 1 <= (day-start).days <= 90:
                            observed[key].add(hashlib.sha256(text.encode('utf-8')).digest())
            check((n, en) == (int(expected['raw']), int(expected['english'])), 'counts for '+appid)
            check(last.isoformat() == meta['last_source_date'], 'date for '+appid)
            result.update({key:len(value) for key, value in observed.items()})
            raw += n
            english += en
            if idx % 25 == 0:
                print(f'{idx}/211 members checked', flush=True)
    check(len(result) == 166 and result == gates, 'decision window counts')
    print(f'PASS: 211 members, {raw} source rows, {english} English; '
          f'166 decision windows including {sum(x < 20 for x in result.values())} below 20.')


if __name__ == "__main__":
    main()
