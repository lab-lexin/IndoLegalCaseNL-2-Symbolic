"""Outcomes of the teacher runs that make the fine-tuning pairs (Section 3.6). Reads saved
files only: data/sft/theft/cases.csv (one row per planned case), the split lists and the
packets, and each batch's summary.json for tokens and calls when it is present. No model
calls, no project code.

  python -B -X utf8 analysis/teacher_data.py

Outcome groups: "clean" is a valid SR with no repair or flag (prompts 0.27: succeeded;
prompts 0.26 stopped a case on any finding, so first_pass_valid is clean too); "repairs or
flags" is a valid SR with findings; "failed" is every other case. Only clean cases became
pairs (cases.csv: pair = yes).
"""
import collections
import csv
import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SFT = ROOT / 'data/sft/theft'
CLEAN = {'succeeded', 'first_pass_valid'}


def group(row):
    if row['outcome'] in CLEAN:
        return 'clean'
    if row['outcome'] == 'succeeded_with_findings':
        return 'repairs or flags'
    return 'failed'


rows = list(csv.DictReader(open(SFT / 'cases.csv', encoding='utf-8')))
for batch in dict.fromkeys(r['batch'] for r in rows):
    n = collections.Counter(group(r) for r in rows if r['batch'] == batch)
    print(batch, sum(n.values()), dict(n))
for part in ('train', 'validation'):
    mine = [r for r in rows if r['split'] == part]
    print(part, len(mine), dict(collections.Counter(group(r) for r in mine)),
          dict(collections.Counter((r['teacher_prompts'], group(r)) for r in mine)),
          'pairs', sum(r['pair'] == 'yes' for r in mine))

# size of the decisions by outcome (source passages, characters and element considerations)
outcome = {r['packet_id']: group(r) for r in rows}
for part in ('train', 'validation'):
    size = collections.defaultdict(list)
    for r in csv.DictReader(open(ROOT / f'data/nl_packets/theft/v1/splits/{part}.csv', encoding='utf-8-sig')):
        d = json.load(open(ROOT / r['packet_path'], encoding='utf-8'))
        size[outcome[r['packet_id']]].append((len(d['passages']), sum(len(x['text']) for x in d['passages']),
                                              sum(len(x['elements']) for x in d['analyses'])))
    for k, v in size.items():
        print(part, k, len(v), 'median passages %.0f characters %.0f element considerations %.0f' % tuple(st.median(x) for x in zip(*v)),
              '| mean %.1f %.0f %.2f' % tuple(st.mean(x) for x in zip(*v)))

# tokens and calls, when the batch outputs are in place (python scripts/fetch_data.py sft)
tokens, calls, missing = collections.Counter(), collections.Counter(), []
for batch in dict.fromkeys(r['batch'] for r in rows):
    summary = SFT / 'silver_generation' / batch / 'summary.json'
    if not summary.is_file():
        missing.append(batch)
        continue
    usage = json.load(open(summary, encoding='utf-8')).get('usage') or {}
    tokens[batch] = (usage.get('reported_tokens') or {}).get('total_tokens') or 0
    calls[batch] = usage.get('model_calls') or 0
if missing:
    print('no summary.json for', ', '.join(missing), '(fetch the sft group for tokens and calls)')
else:
    print('tokens', sum(tokens.values()), 'calls', sum(calls.values()))
