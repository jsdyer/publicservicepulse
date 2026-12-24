"""Collect the Treasury Board workforce adjustment tables independently of PSES."""
from bs4 import BeautifulSoup
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
CFG=json.loads((ROOT/'workforce.json').read_text())
OUT=ROOT/'web'/'workforce'

def check(valid,message):
    if not valid:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encoded(obj):
    return (json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()

def clean(x):
    return ' '.join(x.get_text(' ',strip=True).split())

def number(value):
    s=value.replace(', ',',')
    check(re.fullmatch(r'\d+|\d{1,3}(?:,\d{3})+',s),'unknown count '+value)
    return int(s.replace(',',''))

def stamp(text):
    return dt.datetime.strptime(text,'%B %d, %Y').date().isoformat()

def parse(raw,config=CFG):
    page=BeautifulSoup(raw,'html.parser',from_encoding='utf-8')
    main=page.select_one('main')
    check(main and 'workforce reductions' in clean(main).lower(),'unexpected source page')
    text=clean(main)
    dates=re.findall(r'data is valid as of (\w+ \d+, \d{4})',text,re.I)
    check(len(dates)==2,'review workforce and process dates')
    asof,process=map(stamp,dates)
    notes={x['id']:clean(x.select_one('p')) for x in main.select('tfoot dd[id]')}
    tables=main.select('table')
    check([t.get('id') for t in tables]==['tbl1','tbl2','tbl3','tbl4'],'workforce tables changed')
    def cell(td):
        refs=[]
        for marker in td.select('sup'):
            ref=marker.a['href'].lstrip('#')
            check(ref in notes,'unknown source note')
            refs.append(ref)
            marker.decompose()
        value=clean(td)
        if value=='See above':
            return value,refs
        if value:
            return number(value),refs
        desc=' '.join(notes[x] for x in refs)
        if 'suppressed' in desc:return 'Suppressed',refs
        if 'confirmed' in desc:return 'Pending',refs
        if 'other than career transition' in desc:return 'Other measures',refs
        raise ValueError('unexplained blank workforce count')
    table=tables[0]
    headers=[clean(c) for c in table.select('thead th')]
    check(len(headers)==11 and headers[2:5]==['Number of positions to be reduced',
        'Number of positions to be reduced through WFA/CT','Letters of affected or at-risk status sent']
        and headers[5:]==['Employees','Executives']*3,'workforce headings changed')
    check(headers[1].startswith('Total population as of '),'population baseline missing')
    phase=None
    rows=[]
    totals=None
    for tr in table.select('tbody tr'):
        cols=tr.select('th,td')
        if len(cols)==1:
            phase=clean(cols[0]).replace('( ','(').replace(' ,',',')
            check(re.match(r'Phase \d+',phase),'invalid phase')
            continue
        check(len(cols)==8 and phase and totals is None,'unexpected workforce row')
        org=clean(cols[0])
        vals,refs=map(list,zip(*(cell(td) for td in cols[1:])))
        if org=='Total':
            totals=vals
            continue
        check(org,'organization missing')
        rows.append(dict(org=org,phase=phase,values=vals,notes=refs,row=len(rows)+1))
    orgs={r['org'] for r in rows}
    check(len(rows)>=config['minimum_rows'] and set(config['shortcuts'])<=orgs,'incomplete coverage or bad shortcut')
    check(totals and all(type(v)==int and v>0 for v in totals),'national totals missing')
    check(totals[1]>=totals[3] and totals[2]>=totals[4],'formal processes exceed overall planned cuts')
    check(all(any(v!='See above' for v in r['values']) for r in rows),'empty row')
    outcomes=[]
    for t,n,keyword in zip(tables[1:],[3,4,4],['eligible for a VDP','participated in a SERLO','Option A']):
        cols=t.select('tbody td')
        check(len(cols)==n and keyword in clean(t.select_one('thead')),'outcome table schema changed')
        vals,refs=map(list,zip(*(cell(c) for c in cols)))
        check(all(type(v)==int for v in vals),'missing outcome measure')
        outcomes.append(dict(values=vals,notes=refs))
    eligible,volunteer,accepted=outcomes[0]['values']
    people,*breakdown=outcomes[1]['values']
    check(eligible>=volunteer>=accepted and sum(breakdown)==people,'process counts inconsistent')
    choices=re.search(r'([\d,]+) employees have selected one of the options',text)
    alternation=re.search(r'([\d,]+) have chosen to leave the public service through the alternation process',text)
    return dict(asof=asof,process_date=process,baseline=headers[1].split('as of ')[1],totals=totals,records=rows,
        outcomes=outcomes,notes=notes,option_choices=number(choices[1]) if choices else None,
        alternation=number(alternation[1]) if alternation else None,
        source=config['source'],shortcuts=config['shortcuts'])

def replace(path,blob):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(blob)
    os.replace(f.name,path)

def publish(payload,source_sha,folder=OUT):
    history=folder/'archive'
    history.mkdir(parents=True,exist_ok=True)
    index=folder/'status.json'
    log=json.loads(index.read_bytes())['editions'] if index.exists() else []
    for entry in log:
        check(digest((folder/entry['file']).read_bytes())==entry['sha256'],'archive damaged')
    if log:
        check(all(payload[k]>=log[-1][k] for k in ('asof','process_date')),'a reporting date regressed')
        check(len(payload['records'])>=log[-1]['rows']*.90,'coverage fell by over 10%')
    data=encoded(payload)
    stamp=dict(checked_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),asof=payload['asof'],
        process_date=payload['process_date'],rows=len(payload['records']),
        organizations=len({r['org'] for r in payload['records']}),sha256=digest(data),source_sha256=source_sha)
    if not log or stamp['sha256']!=log[-1]['sha256']:
        name='archive/'+stamp['sha256']+'.json'
        if not (folder/name).exists():replace(folder/name,data)
        check((folder/name).read_bytes()==data,'archive checksum mismatch')
        log.append(dict(stamp,file=name))
    replace(index,encoded(dict(stamp,editions=log)))
    print(json.dumps(stamp))

def main():
    raw=subprocess.check_output(['curl','--silent','--fail','--show-error','--location','--proto','=https',
        '--proto-redir','=https','--retry','2','--max-time','120',CFG['source']])
    publish(parse(raw),digest(raw))

if __name__=='__main__':
    main()
