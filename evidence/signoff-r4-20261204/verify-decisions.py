"""Verify round 4 ERC decisions and exact net membership."""
import argparse
import collections
import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from apply_nc import DECISIONS, report_objects

parser = argparse.ArgumentParser()
parser.add_argument('round3_csv', type=Path)
parser.add_argument('round3_erc', type=Path)
parser.add_argument('work', type=Path)
args = parser.parse_args()
work = args.work
with args.round3_csv.open() as stream:
    rows = [row for row in csv.DictReader(stream) if row['id'] != 'ERC-130']

def key(row):
    return (row['sheet_uuid_path'], row['type'], row['severity'],
            ((row['uuid'], row['kicad_description'], float(row['x_mm']),float(row['y_mm'])),))

before = collections.Counter(report_objects(work/'before/erc.json'))
after = collections.Counter(report_objects(work/'after/erc.json'))
closed_rows = [row for row in rows if int(row['id'][4:]) in DECISIONS]
assert len(rows) == len({row['id'] for row in rows}) == 134
assert before == collections.Counter(map(key, rows))
assert before == collections.Counter(report_objects(args.round3_erc))
assert before - after == collections.Counter(map(key, closed_rows))
assert not after - before
assert not any(v.get('excluded') for s in json.loads((work/'after/erc.json').read_text())['sheets'] for v in s['violations'])
assert json.loads((work/'before/erc.json').read_text())['ignored_checks'] == json.loads((work/'after/erc.json').read_text())['ignored_checks']

def netlist(filename):
    root = ET.parse(filename)
    return {net.get('name'): {(node.get('ref'),node.get('pin')):node.get('pintype') for node in net}
            for net in root.findall('./nets/net')}

input_nets = netlist(work/'baseline.xml')
output_nets = netlist(work/'final.xml')
assert input_nets.keys() == output_nets.keys()
assert all(nodes.keys() == output_nets[name].keys() for name,nodes in input_nets.items())
net_changes = {}
for name,nodes in input_nets.items():
    for pin,pin_type in nodes.items():
        updated = output_nets[name][pin]
        if pin_type != updated:
            assert len(nodes) == 1 and updated == f'{pin_type}+no_connect'
            net_changes[pin] = name
assert net_changes.keys() == {(row['ref'],row['pin']) for row in closed_rows}

with (work/'erc-decisions.csv').open('w',newline='') as stream:
    fields = ['id','type','severity','ref','pin','function','uuid','x_mm','y_mm','sheet_uuid_path','kicad_description',
              'round4_disposition','round4_basis_source','round4_basis','implementation','remaining_reason','after_erc']
    writer = csv.DictWriter(stream,fieldnames=fields)
    writer.writeheader()
    for row in rows:
        record = {field:row[field] for field in fields[:11]}
        number = int(row['id'][4:])
        if number in DECISIONS:
            source, basis = DECISIONS[number]
            record.update(round4_disposition='关闭',round4_basis_source=source,round4_basis=basis,
                          implementation=f'原理图加 NC；单端点网 {net_changes[(row["ref"],row["pin"])]} 导出 +no_connect',
                          after_erc='该对象诊断消失')
        else:
            record.update(round4_disposition='开放',round4_basis_source=row['source'],
                          round4_basis=row['decision'],remaining_reason=row['basis'],
                          after_erc='原对象仍报 error')
        writer.writerow(record)

status = {'baseline_diagnostics':before.total(),'closed':len(closed_rows),'waived':0,
          'open':after.total(),'new_diagnostics':(after-before).total(),
          'closed_ids':[row['id'] for row in closed_rows],
          'open_types':dict(collections.Counter(v[1] for v in after.elements())),
          'matching_round3_objects':True,'nets_unchanged':len(input_nets),
          'pin_members_unchanged':sum(map(len,input_nets.values())),
          'only_pin_type_changes':{f'{ref}.{pin}': 'passive+no_connect' for ref,pin in sorted(net_changes)}}
(work/'erc-reconciliation.json').write_text(json.dumps(status,indent=2)+'\n')
