"""Bounded QC research runner. Uses the owner's normal LEAN authentication.

Inspect is offline. Run creates a NEW project and simulated backtests only.
No orders, live deployment, existing-project overwrites or Object Store deletes.
An ambiguous mutation is persisted and requires reconciliation before retrying.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import re
import time


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    with tmp.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    tmp.replace(path)


@contextmanager
def single_writer(path):
    lock = Path(str(path) + '.lock')
    lock.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.write(fd, json.dumps({'pid': os.getpid(), 'started': now()}).encode())
        os.close(fd)
        fd = None
        yield
    finally:
        if fd is not None:
            os.close(fd)
        lock.unlink()


def validate_spec(spec, base, *, freeze_sources=False):
    if spec.get('schema') != 'yoel-qc-plan-v1':
        raise ValueError('Unknown plan schema')
    if not re.fullmatch(r'[a-f0-9]{40}', spec.get('source_commit', '')):
        raise ValueError('An exact source_commit is required')
    if not spec.get('id') or not isinstance(spec.get('base_parameters'), dict):
        raise ValueError('Missing identity/parameters')
    variants = spec.get('variants', {})
    kind = spec.get('kind', 'strategy')
    if kind not in ('strategy', 'data_build'):
        raise ValueError('Unknown plan kind')
    if variants.get('control') != {}:
        raise ValueError('control must have no overrides')
    for label, changes in variants.items():
        if label != 'control' and kind == 'strategy':
            actual = [k for k, v in changes.items() if spec['base_parameters'].get(k) != v]
            if len(changes) != 1 or len(actual) != 1:
                raise ValueError('Each candidate must change exactly one parameter')
        params = {**spec['base_parameters'], **changes}
        for key, value in params.items():
            if not isinstance(value, str):
                raise ValueError('Parameters must be explicit strings')
            if any(marker in value.upper() for marker in ('REQUIRED_', 'PLACEHOLDER', '${', 'PENDING_', '__NEW_')):
                raise ValueError(f'unresolved parameter: {key}')
    if not spec.get('reference'):
        raise ValueError('Missing baseline reference statistics')
    files = spec.get('files', {})
    if 'main.py' not in files:
        raise ValueError('main.py is required')
    sources = {}
    for name, info in files.items():
        if Path(name).name != name or not name.endswith('.py'):
            raise ValueError('Only explicit Python source filenames are accepted')
        path = (Path(base) / info['path']).resolve()
        data = path.read_bytes()
        if digest(data) != info['sha256']:
            raise ValueError(f'Source hash mismatch: {name}')
        sources[name] = data.decode('utf-8-sig')
        compile(sources[name], name, 'exec')
    result = {'status': 'OFFLINE_VALIDATED', 'files': len(files),
            'source_commit': spec['source_commit'], 'variants': list(variants), 'kind': kind,
            'economic_execution': False, 'qc_compilation': False}
    if freeze_sources:
        result['_source_text'] = sources
    return result


def input_identities(api, project, backtest, max_pages):
    lines = []
    complete = False
    for _ in range(max_pages):
        page = api.log_page(project, backtest, 'PANELDATA', len(lines), len(lines) + 99)
        chunk = page.get('logs', [])
        lines.extend(chunk)
        if len(lines) >= int(page['length']):
            complete = True
            break
        if not chunk:
            break
    if not complete:
        raise ValueError('Input identity logs incomplete; resume collection')
    identities = {}
    for line in lines:
        if 'PANELDATA|' not in line:
            continue
        record = json.loads(line.split('PANELDATA|', 1)[1])
        key, value = record['key'], record['sha256']
        if not isinstance(key, str) or not key or not re.fullmatch('[a-f0-9]{64}', value):
            raise ValueError('Malformed input identities')
        if key in identities and identities[key] != value:
            raise ValueError('Conflicting input identities within one backtest')
        identities[key] = value
    if not identities:
        raise ValueError('Missing input identities; no comparison is accepted')
    return identities


def amount(value):
    return Decimal(str(value).replace('$', '').replace(',', '').replace('%', '').replace(' ', ''))


def statistics_match(actual, expected):
    for key, target in expected.items():
        if key not in actual:
            return False
        try:
            tolerance = Decimal('0') if key in ('Entries', 'Closed', 'Ranked sessions', 'Days') else Decimal('0.01')
            observed, expected = amount(actual[key]), amount(target)
            if not observed.is_finite() or not expected.is_finite():
                return False
            if abs(observed - expected) > tolerance:
                return False
        except (InvalidOperation, TypeError):
            if str(actual[key]) != str(target):
                return False
    return True


def execute(spec_path, state_path, variant, api, *, max_polls=10, poll_seconds=2):
    """Execute/resume one variant with bounded polling. api is a narrow adapter."""
    if not 1 <= max_polls <= 100 or not 0 <= poll_seconds <= 30:
        raise ValueError('Invalid polling budget')
    spec_path, state_path = Path(spec_path), Path(state_path)
    spec = json.loads(spec_path.read_text(encoding='utf-8-sig'))
    sources = validate_spec(spec, spec_path.parent, freeze_sources=True)['_source_text']
    if variant not in spec['variants']:
        raise ValueError('Unknown variant')
    fingerprint = digest(json.dumps(spec, sort_keys=True, separators=(',', ':')).encode())
    parameters = {**spec['base_parameters'], **spec['variants'][variant]}
    prerequisite = spec.get('prerequisite')
    if prerequisite:
        path = spec_path.parent / prerequisite['state']
        prior = json.loads(path.read_text()) if path.exists() else {}
        if (prior.get('plan_sha256') != prerequisite['plan_sha256']
                or not prior.get('baseline_statistics_match')
                or prior.get('runs', {}).get('control', {}).get('status') != 'COMPLETED'):
            raise ValueError('Matching prerequisite control is required before remote creation')
        if any(prior.get('runs', {}).get(name, {}).get('status') != 'COMPLETED'
               or not prior.get('runs', {}).get(name, {}).get('reference_statistics_match')
               for name in prerequisite.get('required_runs', [])):
            raise ValueError('All prerequisite dataset jobs must complete and match')
        if 'project_id' in prerequisite and prior.get('project_id') != prerequisite['project_id']:
            raise ValueError('Ranking prerequisite project differs from the bound dataset')
    with single_writer(state_path):
        state = json.loads(state_path.read_text()) if state_path.exists() else {
            'schema': 'yoel-qc-state-v1', 'plan_sha256': fingerprint, 'created': now(), 'runs': {},
            'uploaded': [], 'baseline_statistics_match': False,
            'baseline_fill_by_fill_parity': 'NOT_YET_VERIFIED'}
        if state['plan_sha256'] != fingerprint:
            raise ValueError('Plan changed; use a new state file')
        if variant != 'control' and spec.get('kind', 'strategy') == 'strategy' and not state.get('baseline_statistics_match'):
            raise ValueError('A completed matching control is required first')

        def persist():
            state['updated'] = now()
            save(state_path, state)

        if state.get('pending_mutation'):
            raise RuntimeError('Ambiguous previous mutation: reconcile the recorded QC action before retry')
        if not state.get('project_id'):
            state['pending_mutation'] = {'action': 'create_project', 'name': f"Yoel panel {spec['id']} {fingerprint[:10]}"}
            persist()
            new_project = api.create_project(state['pending_mutation']['name'])
            if isinstance(new_project, bool) or not isinstance(new_project, int) or new_project <= 0:
                raise RuntimeError('Missing project identifier; reconcile the recorded creation')
            state['project_id'] = new_project
            state.pop('pending_mutation')
            persist()
        project = state['project_id']
        for name, info in spec['files'].items():
            if name in state['uploaded']:
                continue
            state['pending_mutation'] = {'action': 'upload_file', 'project_id': project, 'name': name, 'sha256': info['sha256']}
            persist()
            api.put_file(project, name, sources[name])
            state['uploaded'].append(name)
            state.setdefault('uploaded_text_sha256', {})[name] = digest(sources[name].encode('utf-8'))
            state.pop('pending_mutation')
            persist()
        if not state.get('compile_id'):
            state['pending_mutation'] = {'action': 'compile', 'project_id': project}
            persist()
            new_compile = api.compile(project)
            if not isinstance(new_compile, str) or not new_compile.strip():
                raise RuntimeError('Missing compilation identifier; reconcile the recorded request')
            state['compile_id'] = new_compile
            state.pop('pending_mutation')
            persist()
        if state.get('compile_status') != 'BuildSuccess':
            for attempt in range(max_polls):
                compilation = api.compilation(project, state['compile_id'])
                state['compile_status'] = compilation['state']
                state['compilation'] = compilation
                persist()
                if compilation['state'] == 'BuildError':
                    raise RuntimeError('QC compilation failed; see receipt')
                if compilation['state'] == 'BuildSuccess':
                    break
                if attempt + 1 < max_polls:
                    time.sleep(poll_seconds)
            if state.get('compile_status') != 'BuildSuccess':
                return state
        run = state['runs'].setdefault(variant, {'parameters': parameters, 'status': 'PREPARED'})
        if run['parameters'] != parameters:
            raise ValueError('Recorded parameters differ')
        if run.get('status') == 'COMPLETED':
            return state
        if run.get('status') == 'SUBMITTING' and not run.get('backtest_id'):
            raise RuntimeError('Ambiguous backtest submission: reconcile by recorded name; do not resubmit')
        if not run.get('backtest_id'):
            run.update(status='SUBMITTING', name=f"{spec['id']}-{variant}-{fingerprint[:10]}", submitted_at=now())
            persist()
            new_backtest = api.submit(project, state['compile_id'], run['name'], parameters)
            if not isinstance(new_backtest, str) or not new_backtest.strip():
                raise RuntimeError('Missing backtest identifier; reconcile the recorded submission')
            run['backtest_id'] = new_backtest
            run['status'] = 'RUNNING'
            persist()
        for attempt in range(max_polls):
            result = api.read(project, run['backtest_id'])
            run['last_polled'] = now()
            run['result'] = result
            persist()
            if result.get('error'):
                run['status'] = 'FAILED'
                persist()
                raise RuntimeError('QC backtest failed; see result in receipt')
            if result.get('completed') and result.get('progress') == 1:
                returned = result.get('parameterSet')
                if not isinstance(returned, dict) or any(str(returned.get(k)) != v for k, v in parameters.items()):
                    run['status'] = 'PARAMETER_MISMATCH'
                    persist()
                    raise ValueError('Returned parameters do not match the frozen trial')
                if spec.get('require_input_identity'):
                    run['input_identities'] = input_identities(api, project, run['backtest_id'], max_polls)
                    expected_keys = spec.get('expected_input_keys_by_variant', {}).get(variant, spec.get('expected_input_keys'))
                    if expected_keys is not None:
                        expected_keys = [key.replace('{project_id}', str(project)) for key in expected_keys]
                    if expected_keys is not None and set(run['input_identities']) != set(expected_keys):
                        run['status'] = 'INPUT_KEYS_MISMATCH'
                        persist()
                        raise ValueError('Observed input identities omit or add expected keys')
                    if (variant != 'control' and spec.get('kind', 'strategy') == 'strategy'
                            and run['input_identities'] != state['runs']['control'].get('input_identities')):
                        run['status'] = 'INPUT_IDENTITY_MISMATCH'
                        persist()
                        raise ValueError('Candidate input identities differ from its control')
                run['status'] = 'COMPLETED'
                reference = spec.get('references', {}).get(variant, spec['reference'])
                run['reference_statistics_match'] = statistics_match(result.get('runtimeStatistics', {}), reference)
                if variant == 'control':
                    state['baseline_statistics_match'] = run['reference_statistics_match']
                persist()
                return state
            if attempt + 1 < max_polls:
                time.sleep(poll_seconds)
        return state


class LeanCloud:
    def __init__(self):
        # Normal SDK authentication; credentials are neither read nor exported here.
        from lean.container import container
        from lean.models.api import QCLanguage
        self.api = container.api_client
        self.language = QCLanguage.Python

    def create_project(self, name):
        return self.api.projects.create(name, self.language, None).projectId

    def put_file(self, project, name, content):
        method = self.api.files.update if name == 'main.py' else self.api.files.create
        method(project, name, content)

    def compile(self, project):
        return self.api.compiles.create(project).compileId

    def compilation(self, project, compilation):
        value = self.api.compiles.get(project, compilation)
        return {'state': value.state.value, 'description': str(value)}

    def submit(self, project, compilation, name, parameters):
        return self.api.backtests.create(project, compilation, name, parameters).backtestId

    def read(self, project, backtest):
        return self.api.get('backtests/read', {'projectId': project, 'backtestId': backtest})['backtest']

    def log_page(self, project, backtest, tag, start, end):
        return self.api.post('backtests/read/log', {'projectId': project, 'backtestId': backtest,
            'query': tag + '|', 'start': start, 'end': end})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['inspect', 'run'])
    parser.add_argument('--spec', type=Path, required=True)
    parser.add_argument('--state', type=Path)
    parser.add_argument('--variant', default='control')
    parser.add_argument('--max-polls', type=int, default=10)
    parser.add_argument('--poll-seconds', type=float, default=2)
    args = parser.parse_args()
    spec = json.loads(args.spec.read_text(encoding='utf-8-sig'))
    check = validate_spec(spec, args.spec.parent)
    if args.action == 'inspect':
        print(json.dumps(check, indent=2))
        return 0
    if args.state is None:
        parser.error('--state is required for run')
    try:
        api = LeanCloud()
    except ModuleNotFoundError as exc:
        print(json.dumps({'status': 'BLOCKED_DEPENDENCY', 'missing': exc.name,
                          'economic_execution': False, 'instruction': 'Use the authenticated LEAN environment already used for this repository.'}))
        return 2
    state = execute(args.spec, args.state, args.variant, api, max_polls=args.max_polls, poll_seconds=args.poll_seconds)
    print(json.dumps({'project_id': state.get('project_id'), 'compile_status': state.get('compile_status'),
                      'runs': {k: {'status': v['status'], 'backtest_id': v.get('backtest_id')} for k, v in state['runs'].items()},
                      'baseline_statistics_match': state['baseline_statistics_match'],
                      'baseline_fill_by_fill_parity': state['baseline_fill_by_fill_parity']}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
