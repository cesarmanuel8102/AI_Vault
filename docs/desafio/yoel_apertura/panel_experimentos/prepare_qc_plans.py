"""Translate reviewed generated packages into immutable, runnable QC plans.

Does not contact QC. SEL plans remain explicitly unresolved until all three
ranking jobs have completed in their isolated project and passed parity.
"""
import argparse
import hashlib
import json
from pathlib import Path

from cloud_runner import digest, save, validate_spec

HERE = Path(__file__).resolve().parent
COMMIT = '8bd3474df8bedb62048de0ca12ddc55a54c5e508'


def plan_digest(plan):
    return digest(json.dumps(plan, sort_keys=True, separators=(',', ':')).encode())


def files_for(directory, expected, output):
    from os.path import relpath
    result = {}
    for name, expected_hash in expected.items():
        path = directory / name
        actual = digest(path.read_bytes())
        if actual != expected_hash:
            raise ValueError('Generated package changed: ' + str(path))
        result[name] = {'path': Path(relpath(path, output)).as_posix(), 'sha256': actual}
    return result


def base_plan(identity, files, parameters, reference, *, kind='strategy'):
    return {'schema': 'yoel-qc-plan-v1', 'id': identity, 'kind': kind,
            'source_commit': COMMIT, 'files': files, 'base_parameters': parameters,
            'variants': {'control': {}}, 'reference': reference,
            'economic_status': 'NOT_RUN', 'research_status': 'EXPLORATORY',
            'log_tags': ['BOOK', 'CHECK', 'PANELDATA', 'PANELENTRY', 'PANELEXIT', 'TPNET',
                         'EXPIRY', 'LIQUIDITY', 'RANK_PREFIX', 'SELECT'],
            'acceptance_limit': 'Statistics gate is provisional; fill/exercise/cash reconciliation remains required.'}


def changed(control, candidate):
    return {key: value for key, value in candidate.items() if control.get(key) != value}


def prepare(output=HERE / 'generated/qc_plans', rank_state=None):
    from os.path import relpath
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    exit_root, selection_root = HERE / 'generated/exits', HERE / 'generated/selection'
    exits = json.loads((exit_root / 'manifest.json').read_text())
    selection = json.loads((selection_root / 'manifest.json').read_text())
    cases = json.loads((selection_root / 'cases.json').read_text())
    receipt = next(r for r in json.loads((HERE.parent / 'corridas_qc.json').read_text(encoding='utf-8-sig'))
                   if r['serie'] == 'yoel_0925_2020_2026' and r['brazo'] == 'todos')
    references = {k: receipt['indicadores'][k] for k in ('Entries', 'Closed', 'Net Profit', 'Fees', 'Holdings', 'Unrealized')}
    runs = {r['experiment_id']: r for r in exits['runs']}
    original = base_plan('EXIT-BASE', files_for(exit_root/'original', exits['code_packages']['original']['sha256'], output),
                         runs['EXIT-BASE']['parameters'], references)
    original['published_reference'] = {'project_id': receipt['projectId'], 'backtest_id': receipt['backtestId']}
    instrumented = base_plan('EXIT-CTRL', files_for(exit_root/'common', exits['code_packages']['common']['sha256'], output),
                             runs['EXIT-CTRL']['parameters'], references)
    for name in ('PER-01', 'CAP-01'):
        instrumented['variants'][name] = changed(instrumented['base_parameters'], runs[name]['parameters'])
    instrumented.update(require_input_identity=True, expected_input_keys=exits['required_object_store_keys'],
                        prerequisite={'state': Path(relpath(HERE/'runs/exit_original.state.json', output)).as_posix(),
                                      'plan_sha256': plan_digest(original)})
    plans = {'exit_original': original, 'exits': instrumented}

    rank_jobs = cases['rank_jobs']
    rank = base_plan('RANK-CAP-PREFIX', files_for(selection_root/'rank_prefix', selection['projects']['rank_prefix']['files'], output),
                     rank_jobs[0]['parameters'], {'Top1 parity': 'PASS', 'Rank schema': 'yoel-ranked-prefix/v1'}, kind='data_build')
    rank.update(require_input_identity=True, expected_input_keys_by_variant={})
    job_names = ['control'] + [job['name'] for job in rank_jobs[1:]]
    for name, job in zip(job_names, rank_jobs):
        if name != 'control':
            rank['variants'][name] = changed(rank['base_parameters'], job['parameters'])
        rank['expected_input_keys_by_variant'][name] = [job['parameters']['rank_reference_key'],
            '41381690/cap-deltas.json', '41381396/yoel-frozen-0925.json',
            '{project_id}/' + job['output_segment'] + '.json']
    plans['rank_cap'] = rank

    ranked_project = None
    if rank_state is not None:
        state = json.loads(Path(rank_state).read_text())
        if state.get('plan_sha256') != plan_digest(rank):
            raise ValueError('Ranking state belongs to a different frozen plan')
        if any(state.get('runs', {}).get(name, {}).get('status') != 'COMPLETED'
               or not state['runs'][name].get('reference_statistics_match') for name in job_names):
            raise ValueError('All three ranking jobs must complete with top-1 parity')
        ranked_project = str(state['project_id'])

    for index, pair in enumerate(cases['pairs']):
        params = dict(pair['control'])
        if pair['requires_rank_jobs'] and ranked_project is not None:
            params['rank_project'] = ranked_project
        package = pair['project']
        short_window = pair['window'].replace('cartera-cap-', '').replace('baseamplia-cap-', 'all-')
        filename = pair['experiment'].lower().replace('-', '_') + '_' + short_window
        plan = base_plan(pair['experiment'] + '-' + short_window,
            files_for(selection_root/package, selection['projects'][package]['files'], output),
            params, pair['incumbent_reference']['metricas'])
        plan['variants'][pair['experiment']] = {pair['changed_parameter']: pair['candidate'][pair['changed_parameter']]}
        plan['require_input_identity'] = True
        plan['expected_input_keys'] = [params['rank_project'] + '/' + segment + '.json' for segment in params['segments'].split(',')]
        if 'membership' in params:
            plan['expected_input_keys'].append(params['membership'])
        if pair['requires_rank_jobs']:
            rank_state_path = Path(rank_state).resolve() if rank_state is not None else HERE/'runs/rank_cap.state.json'
            plan['prerequisite'] = {'state': Path(relpath(rank_state_path, output)).as_posix(),
                                   'plan_sha256': plan_digest(rank), 'required_runs': job_names}
            if ranked_project is not None:
                plan['prerequisite']['project_id'] = int(ranked_project)
            plan['binding_status'] = 'BOUND_TO_COMPLETED_RANK_JOBS' if ranked_project else 'NEEDS_COMPLETED_RANK_JOBS'
        plan['published_reference'] = pair['incumbent_reference']
        if 'source_binding' in pair:
            plan['source_binding'] = pair['source_binding']
        plan['exploratory_threshold'] = pair.get('exploratory_threshold', False)
        plans[filename] = plan

    index = {'source_commit': COMMIT, 'status': 'PREPARED_NOT_RUN', 'plans': [],
             'state_directory': '../../runs', 'ranking_project': ranked_project}
    for name, plan in plans.items():
        path = output / (name + '.json')
        save(path, plan)
        try:
            validation = validate_spec(plan, output)
        except ValueError as exc:
            if 'unresolved parameter' not in str(exc):
                raise
            validation = {'status': 'BLOCKED_UNRESOLVED_RANK_PROJECT', 'economic_execution': False}
        index['plans'].append({'name': name, 'path': path.name, 'sha256': plan_digest(plan),
                               'variants': list(plan['variants']), 'validation': validation})
    save(output / 'index.json', index)
    return index


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=HERE/'generated/qc_plans')
    p.add_argument('--rank-state', type=Path)
    args = p.parse_args()
    print(json.dumps(prepare(args.output, args.rank_state), indent=2))
