"""Reconstruct S1 extraction and sampling; no network, private paths or model calls."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from extract import digest, plain_text, quote_candidates

BASE = Path(__file__).resolve().parent
csv.field_size_limit(16 * 1024 * 1024)
CUTOFF = '2024-12-01'
SEED = 'PatchCheck-E60-2026-11-02|'
ACTION = re.compile(r'\b(fixed|fixes|resolved|corrected|improved|reduced|optimised|optimized)\b', re.I)
SYMPTOM = re.compile(r'crash|freez|freezing|stutter|performance|frame.?rate|\bfps\b|\bhang(?:ing|s)?\b', re.I)
EXCLUDE = re.compile(r'\b(will|working on|plan to|aim to|intend|upcoming|known issues)\b', re.I)


def require(test, message):
    if not test:
        raise ValueError(message)


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        yield from csv.DictReader(handle)


def js(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def from_captures(folders):
    paths = {p.name: p for d in folders for p in d.glob('*.json')}
    seen = set()
    for record in read(BASE / 'news-files.csv'):
        name = record['request'] + '.json'
        require(name in paths, 'Need normalized capture ' + name)
        data = paths[name].read_bytes()
        require(sha(data) == record['sha256'], 'Changed news file: ' + name)
        app = record['appid']
        for item in json.loads(data)['appnews']['newsitems']:
            if item.get('appid') is not None and str(item['appid']) != app:
                continue
            sid = ':'.join([record['request'].rsplit('-r', 1)[0], 'update',
                            app, str(item['gid']), digest(item)])
            if sid in seen:
                continue
            seen.add(sid)
            when = datetime.fromtimestamp(item['date'], timezone.utc)
            yield {'update_snapshot_id': sid, 'appid': app, 'source_url': item['url'],
                   'published_at_utc': when.isoformat().replace('+00:00', 'Z'),
                   'body_source': item['contents']}


def from_tables(paths, sources):
    require(sorted(sha(p.read_bytes()) for p in paths) == sorted(sources['table_sha256']),
            'Expected the five byte-identical update tables')
    for p in paths:
        yield from read(p)


def produce(rows):
    """Hash every original fix and quote; expose only numeric rule results."""
    spans, full, bodies, fix_hashes = [], {}, [], []
    all_games, dated = set(), set()
    n = 0
    for update in rows:
        app, date = update['appid'], update['published_at_utc']
        plain = plain_text(update['body_source'])
        if 'body_plain' in update:
            require(plain == update['body_plain'], 'Normalized text differs')
        update['body_plain'] = plain
        bodies.append(digest([app, update['update_snapshot_id'], update['source_url'], date, plain]))
        all_games.add(app)
        if date < CUTOFF:
            n += 1
            dated.add(app)
        for fix in quote_candidates(update):
            fid, quote = fix['fix_id'], fix['claim_quote']
            fix_hashes.append(digest(fix))
            if fix['claim_specificity'] != 'specific':
                continue
            key = (date, update['source_url'], update['update_snapshot_id'], fix['quote_start'], fid)
            flags = [int(bool(rule.search(quote))) for rule in (ACTION, SYMPTOM, EXCLUDE)]
            full[fid] = dict(quote=quote, published_at=date, appid=app)
            spans.append((app, key, flags))
    projected = []
    for i, (app, key, flags) in enumerate(sorted(spans), 1):
        projected.append([app, key[0], str(i), key[-1], *map(str, flags)])
    stats = dict(announcements=len(bodies), games=len(all_games), before_cutoff=n,
                 games_before_cutoff=len(dated), provisional=len(fix_hashes),
                 specific=len(projected), body_check=digest(sorted(bodies)),
                 span_check=digest(sorted(fix_hashes)))
    return projected, full, stats


def verify_archive(path, sources):
    """Optional: check central-directory metadata without reading review text."""
    observed = {}
    apps = set(sources['update_appids'])
    with ZipFile(path) as z:
        for file in z.infolist():
            m = re.fullmatch(r'Game Reviews/(\d+)_(\d+)\.csv', file.filename)
            if m and m[1] in apps:
                observed[m[1]] = [file.file_size, file.CRC, int(m[2])]
    require(observed == sources['members'], 'Review archive member metadata changed')


def select(repo, spans, sources, raw):
    """Select from the full projected inventory *before* inspecting published results."""
    protocol = js(repo / 'evaluations/2026-11-02/evidence/protocol-v3.frozen.json')['sampling']
    initial = set(sources['initial_exclusions'])
    development = set(map(str, protocol['development_game_exclusions']))
    utilities = set(map(str, protocol['excluded_non_game_appids']))
    require((len(initial), len(development), len(utilities)) == (29, 62, 4), 'Exclusions differ')
    members = sources['members']
    leads = defaultdict(list)
    for app, date, order, fid, action, symptom, excluded in spans:
        if app in initial or app not in members or date >= CUTOFF:
            continue
        if (action, symptom, excluded) == ('1', '1', '0'):
            leads[app].append((date, int(order), fid))
    require(sum(map(len, leads.values())) == 1704, 'Wrong number of lead spans')
    order = sorted((a for a in leads if members[a][0] <= 50_000_000),
                   key=lambda a: sha((SEED + a).encode('utf-8')))
    require(len(order) == 211, 'Wrong game frame')
    gates = {r['fix_id']: r for r in read(BASE / 'gates.csv')}
    chosen, stages, reasons = [], [], Counter()
    for app in order:
        status = 'held'
        if len(chosen) >= 60:
            status = 'outside_prefix'
        elif app in development:
            status = 'development'
        elif app in utilities:
            status = 'non_game'
        else:
            for date, _, fid in sorted(leads[app]):
                g = gates.pop(fid)
                if int(g['window_count']) < 20:
                    reasons['sparse'] += 1
                    continue
                if g['scope'] == 'held':
                    reasons['scope'] += 1
                    continue
                require(g['scope'] == 'in_scope', 'Unrecorded scope decision')
                if g['event'] == 'quote_absent':
                    reasons['quote_absent'] += 1
                    continue
                require(g['event'] == 'matched', 'Unrecorded event verification')
                chosen.append((app, date, fid, g))
                status = 'selected'
                break
        stages.append(status)
    require(not gates and reasons == dict(sparse=54, scope=49, quote_absent=3),
            'Prefix gate history changed')
    require(Counter(stages) == dict(selected=60, held=17, development=8, non_game=1,
                                    outside_prefix=125), 'Prefix stages changed')

    # Published data are targets of this comparison, not selection inputs.
    archived = list(read(repo / 'replay/s1-frame/screening.csv'))
    require([r['appid'] for r in archived] == order, 'Order changed')
    for i, (app, entry) in enumerate(zip(order, archived)):
        require(len(leads[app]) == int(entry['leads']) and stages[i] == entry['stage']
                and members[app][0] == int(entry['member_bytes']), 'Frame mismatch: ' + app)
    expected = js(repo / 'evaluations/2026-11-03/inputs/queries.json')
    require(len(expected) == len(chosen) == 60, 'Query count changed')
    output = []
    for i, (app, date, fid, gate) in enumerate(chosen, 1):
        q = expected[i-1]
        quote = raw[fid]['quote'] if raw else q['quote']
        url = f"https://store.steampowered.com/news/app/{app}/view/{gate['event_id']}"
        query = dict(query_id=f'E60-Q{i:03d}', appid=app, game=q['game'], quote=quote,
                     published_at=date, source_url=url)
        require(sha(quote.encode()) == gate['quote_sha256'] and query == q,
                'Statement, identifier, event or time changed: ' + app)
        require(archived[order.index(app)]['selected_pairs'] == gate['window_count'],
                'Window count differs: ' + app)
        output.append(query)
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, default=BASE.parents[1], help='Repository root')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--captures', type=Path, nargs='+', help='Directories of saved news JSON')
    mode.add_argument('--tables', type=Path, nargs=5, help='Archived update CSVs')
    p.add_argument('--archive', type=Path, help='Optional Mendeley v2 ZIP')
    p.add_argument('--output', type=Path, help='New query JSON file (will not overwrite)')
    args = p.parse_args()
    for name, expected in js(BASE / 'sha256.json').items():
        require(sha((BASE / name).read_bytes()) == expected, 'Checksum mismatch: ' + name)
    sources = js(BASE / 'inventory.json')
    if args.archive:
        verify_archive(args.archive, sources)
    spans = [list(r.values()) for r in read(BASE / 'spans.csv')]
    raw = {}
    if args.captures or args.tables:
        rows = (from_captures(args.captures) if args.captures
                else from_tables(args.tables, sources))
        regenerated, raw, checks = produce(rows)
        require(checks == sources['checks'] and regenerated == spans, 'Extraction differs')
        print('Re-extracted 33,482 updates; 8,403 proposed spans, 4,492 specific.')
    else:
        print('Projected span flags only; no source text re-extracted.')
    queries = select(args.repo, spans, sources, raw)
    if args.output:
        with args.output.open('x', encoding='utf-8', newline='\n') as f:
            json.dump(queries, f, ensure_ascii=False, indent=2)
            f.write('\n')
    print('PASS: 1,704 leads; 211 games; prefix 86 = 9 excluded + 17 held + 60 selected.')
    print('All 60 queries match. Saved window counts, scope decisions and event checks used.')


if __name__ == '__main__':
    main()
