"""Flag evidence of a parent-versus-consolidated earnings scope mismatch."""

import argparse
import csv
import hashlib
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re

from lxml import html

PARENT = re.compile(r'^net (?:income|loss|\(loss\)|\(income\)).{0,30}\battributable to\b.{0,90}'
                    r'\b(?:parent|company|stockholders|shareholders)\b', re.I)
NCI = re.compile(r'non[ -]?controlling interest', re.I)
TOTAL = re.compile(r'^net (?:income|loss|\(loss\)|\(income\))(?:\s*\((?:loss|income)\))?$', re.I)
NUMBER = re.compile(r'(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?')
SCALE = {'thousands': 3, 'millions': 6, 'billions': 9}
EPS = {'us-gaap:earningspersharediluted', 'us-gaap:earningspersharebasic',
       'us-gaap:incomecontinuingoperationspersharediluted'}
OPERATIONS = {'us-gaap:operatingincomeloss', 'us-gaap:revenues', 'us-gaap:salesrevenuenet',
              'us-gaap:revenuefromcontractwithcustomerexcludingassessedtax'}


def clean(node):
    return ' '.join(node.text_content().replace('\u200b', '').split())


def starts(rows, end, accession):
    return {row['start'] for row in rows
            if row['accn'] == accession and row['end'] == end and 'start' in row
            and 75 <= (date.fromisoformat(end) - date.fromisoformat(row['start'])).days + 1 <= 105}


def context_ids(tree, cik, start, end):
    matched = set()
    for context in tree.iter('xbrli:context'):
        identifiers = list(context.iter('xbrli:identifier'))
        period_start = list(context.iter('xbrli:startdate'))
        period_end = list(context.iter('xbrli:enddate'))
        if (len(identifiers) == len(period_start) == len(period_end) == 1
                and clean(identifiers[0]).lstrip('0') == str(cik)
                and clean(period_start[0]) == start and clean(period_end[0]) == end
                and not any(len(node) for node in context.iter('xbrli:segment', 'xbrli:scenario'))):
            matched.add(context.get('id'))
    return matched


def signs_and_values(fact):
    visible = clean(fact)
    if not NUMBER.fullmatch(visible):
        return None
    scale = int(fact.get('scale', 0))
    magnitude = Decimal(visible.replace(',', '')).scaleb(scale)
    tagged = -magnitude if fact.get('sign') == '-' else magnitude
    cell = next(fact.iterancestors('td'), None)
    if cell is None:
        return None
    block = clean(cell)
    next_cell = cell.getnext()
    close = clean(next_cell) if next_cell is not None and next_cell.tag == 'td' else ''
    has_parentheses = '(' in block and (')' in block or close == ')')
    has_minus = block.lstrip('$ ').startswith(('−', '-'))
    printed = -magnitude if has_parentheses or has_minus else magnitude
    return printed, tagged, scale


def nearby_scales(table):
    intro = [clean(row) for row in table.xpath('./tr | ./tbody/tr')[:5]]
    for node in (table, table.getparent()):
        if node is None:
            continue
        for sibling in node.itersiblings(preceding=True):
            if not isinstance(sibling.tag, str):
                continue
            if sibling.tag == 'table' or sibling.xpath('.//table'):
                break
            text = clean(sibling)
            if text:
                intro.append(text)
                if len(intro) >= 9:
                    break
    return {SCALE[word.lower()] for text in intro
            for word in re.findall(r'\bin\s+(thousands|millions|billions)\b', text, re.I)}


def scan(entry, sources):
    ticker = entry['ticker']
    out = {'ticker': ticker, 'accession': entry.get('accession', ''), 'end': entry.get('end', ''),
           'filing_url': entry.get('filing_url', ''), 'status': 'unavailable'}
    if 'error' in entry:
        return out, []
    facts = json.loads((sources / f'{ticker}.json').read_text())
    standard = facts['NetIncomeLoss']
    profit_loss = facts['ProfitLoss']
    end = entry['end']
    accession = entry['accession']
    quarter = starts(standard + profit_loss, end, accession)
    out['status'] = 'ambiguous_period'
    if len(quarter) != 1:
        return out, []
    start = quarter.pop()
    out['start'] = start
    base = {item['val'] for item in standard if item['accn'] == accession and
            item['end'] == end and item.get('start') == start}
    out['status'] = 'missing_or_ambiguous_baseline'
    if len(base) != 1:
        return out, []
    baseline = base.pop()
    out.update(status='no_unique_statement', baseline=baseline)
    payload = (sources / f'{ticker}.html').read_bytes()
    if hashlib.sha256(payload).hexdigest() != entry['filing_sha256']:
        raise ValueError(f'{ticker}: filing hash differs from frozen source')
    tree = html.fromstring(payload)
    contexts = context_ids(tree, entry['cik'], start, end)
    usd = {node.get('id') for node in tree.iter('xbrli:unit')
           if len(node) == 1 and clean(node[0]) == 'iso4217:USD'}
    tables = {}
    for fact in tree.iter('ix:nonfraction'):
        if fact.get('contextref') not in contexts:
            continue
        table = next(fact.iterancestors('table'), None)
        row = next(fact.iterancestors('tr'), None)
        if table is None or row is None or not len(row):
            continue
        tag = fact.get('name', '').lower()
        group = tables.setdefault(table, {'tags': set(), 'rows': []})
        group['tags'].add(tag)
        if fact.get('unitref') not in usd:
            continue
        label = clean(row[0])
        if not (PARENT.search(label) or TOTAL.fullmatch(label) or NCI.search(label) or tag == 'us-gaap:netincomeloss'):
            continue
        amounts = signs_and_values(fact)
        if amounts is not None:
            printed, tagged, scale = amounts
            group['rows'].append({'label': label, 'tag': fact.get('name'), 'id': fact.get('id'),
                                  'printed': printed, 'tagged': tagged, 'scale': scale})
    candidates = [(table, group['rows']) for table, group in tables.items()
                  if group['tags'] & EPS and group['tags'] & OPERATIONS
                  and any(row['tag'].lower() == 'us-gaap:netincomeloss' for row in group['rows'])]
    observed = [row for _, rows in candidates for row in rows]
    if len(candidates) != 1:
        return out, observed
    table, rows = candidates[0]
    parents = [row for row in rows if PARENT.search(row['label']) and not NCI.search(row['label'])]
    totals = [row for row in rows if TOTAL.fullmatch(row['label']) and row['tag'].lower() == 'us-gaap:netincomeloss']
    out['status'] = 'scope_unresolved'
    if len(parents) != 1:
        return out, observed
    parent = parents[0]
    if (parent['tag'].lower() == 'us-gaap:netincomeloss' and parent['printed'] == baseline):
        out.update(status='parent_agrees', parent=parent['printed'], parent_id=parent['id'], parent_tag=parent['tag'])
        return out, observed
    if len(totals) != 1 or totals[0]['tagged'] != baseline or totals[0]['printed'] != baseline:
        return out, observed
    scales = nearby_scales(table)
    if len(scales) != 1 or any(row['scale'] not in scales for row in [parent, totals[0]]):
        return out, observed
    interest = [row for row in rows if NCI.search(row['label'])]
    if (len(interest) == 1 and interest[0]['scale'] in scales
            and baseline - interest[0]['printed'] == parent['printed'] and parent['printed'] != baseline):
        out.update(status='scope_warning', parent=parent['printed'], parent_id=parent['id'],
                   parent_tag=parent['tag'], standard_id=totals[0]['id'], nci_id=interest[0]['id'])
    return out, observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('sources', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    entries = json.loads(args.manifest.read_text())
    checked = []
    observed = {}
    for entry in entries:
        result, rows = scan(entry, args.sources)
        checked.append(result)
        observed[entry['ticker']] = rows
    fields = ['ticker', 'accession', 'start', 'end', 'baseline', 'status', 'parent',
              'parent_tag', 'parent_id', 'standard_id', 'nci_id', 'filing_url']
    with args.output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(checked)
    args.output.with_suffix('.json').write_text(json.dumps(observed, default=str, indent=2) + '\n')


if __name__ == '__main__':
    main()
