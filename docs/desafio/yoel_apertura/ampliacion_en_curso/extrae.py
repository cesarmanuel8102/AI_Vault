from pathlib import Path
import sys,requests,time,concurrent.futures
r=Path(__file__).resolve().parent;sys.path.insert(0,str(r/'libs'))
import duckdb
d=r/'pre';d.mkdir(exist_ok=True)
rev='776328445b7ac6e7815ef3a483e9c8ded1eb6d56'
def collect(m):
    result=d/(m+'.parquet')
    if result.exists():return
    path=r/'sample.parquet' if m=='2020-01' else d/(m+'.origen')
    if not path.exists():
        part=path.with_suffix('.download')
        for attempt in range(4):
            try:
                url=f'https://huggingface.co/datasets/mito0o852/OHLCV-1m/resolve/{rev}/data/ohlcv_{m}.parquet?download=true'
                with requests.get(url,stream=True,timeout=(20,90)) as resp:
                    resp.raise_for_status()
                    with part.open('wb') as f:
                        for chunk in resp.iter_content(1048576):f.write(chunk)
                part.replace(path);break
            except requests.RequestException:
                if attempt==3:raise
                time.sleep(5)
    conn=duckdb.connect(config={'threads':3})
    # Timestamp labels checked against market open/last normal trading minute, handled below.
    sql="""copy (with times as (select ticker, (timestamp at time zone 'America/New_York') t, close, volume, open, high, low from read_parquet(?)), z as
    (select ticker,cast(t as date) as dt,hour(t)*60+minute(t) m,close,volume,open,high,low from times)
    select ticker,dt,sum(volume) filter(where m between 510 and 564 and volume>0) v,
    count(*) filter(where m between 510 and 564 and volume>0) n,
    max(m) filter(where m between 510 and 564 and volume>0) last_m,
    arg_max(close,m) filter(where m between 510 and 564 and volume>0) pre,
    max(close) filter(where m=959) cl,max(close) filter(where m=779) half_cl,
    max(close) filter(where m=960) cl1600,
    max(close) filter(where m=780) half1300
    from z group by ticker,dt) to ? (format parquet)"""
    tmp=d/(m+'.partial');conn.execute(sql,[str(path),str(tmp)]);conn.close();tmp.replace(result)
    if path.parent==d:path.unlink()
    print(m,flush=True)
months=[f'{y}-{m:02d}' for y in range(2019,2027) for m in range(1,13) if '2019-12'<=f'{y}-{m:02d}'<='2026-03']
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:list(e.map(collect,months))


