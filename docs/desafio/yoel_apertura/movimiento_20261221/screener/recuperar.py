from pathlib import Path
import io,zipfile,json,requests
from lean.container import container
r=Path(__file__).resolve().parent
d=json.loads((r/'result.json').read_text())
url=container.api_client.object_store.get([str(d['projectId'])+'/result.json'],d['organizationId'],container.logger)
resp=requests.get(url,timeout=60);resp.raise_for_status()
if zipfile.is_zipfile(io.BytesIO(resp.content)):
    with zipfile.ZipFile(io.BytesIO(resp.content)) as archive:
        content=archive.read(next(n for n in archive.namelist() if n.endswith('result.json')))
else:content=resp.content
data=json.loads(content);assert sum(x[3] for x in data['daily'])==int(d['runtimeStatistics']['Evaluated']) and len(data['symbols'])==sum(x[4] for x in data['daily'])
(r/'scan.json').write_bytes(content);print(len(data['symbols']))

