import copy
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

try:
    import cloud_runner as runner
except ImportError:
    runner = None


class FakeCloud:
    def __init__(self):
        self.created = 0
        self.submitted = 0
        self.result = None

    def create_project(self, name):
        self.created += 1
        return 321

    def put_file(self, project, name, content):
        pass

    def compile(self, project):
        return 'compile-1'

    def compilation(self, project, compilation):
        return {'state': 'BuildSuccess'}

    def submit(self, project, compilation, name, parameters):
        self.submitted += 1
        self.result = {'completed': True, 'progress': 1, 'parameterSet': parameters,
                       'runtimeStatistics': {'Entries': '2', 'Net Profit': '$10.00', 'Fees': '-$2.00', 'Holdings': '$0.00'}}
        return 'backtest-1'

    def read(self, project, backtest):
        return self.result

    def log_page(self, project, backtest, tag, start, end):
        return {'logs': [tag + '|{"key":"rank/key","sha256":"' + 'a'*64 + '"}'], 'length': 1}


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(runner, 'cloud_runner implementation is missing')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        code = b'print("research")\n'
        (self.root / 'main.py').write_bytes(code)
        self.spec = {'schema': 'yoel-qc-plan-v1', 'id': 'TEST', 'source_commit': '8bd3474df8bedb62048de0ca12ddc55a54c5e508',
                     'files': {'main.py': {'path': 'main.py', 'sha256': hashlib.sha256(code).hexdigest()}},
                     'base_parameters': {'checks': 'm5', 'allocation': '0.1', 'flag': 'true'},
                     'variants': {'control': {}, 'candidate': {'flag': 'false'}},
                     'reference': {'Entries': '2', 'Net Profit': '$10.00', 'Fees': '-$2.00', 'Holdings': '$0.00'}}
        self.spec_path = self.root / 'spec.json'
        self.spec_path.write_text(json.dumps(self.spec))
        self.state_path = self.root / 'state.json'

    def test_two_parameter_candidate_rejected(self):
        self.spec['variants']['candidate']['allocation'] = '0.2'
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            runner.validate_spec(self.spec, self.root)

    def test_hash_drift_rejected_before_cloud_mutation(self):
        (self.root / 'main.py').write_text('different')
        api = FakeCloud()
        with self.assertRaisesRegex(ValueError, 'hash'):
            runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        self.assertEqual(api.created, 0)

    def test_control_completed_resumes_without_duplicate(self):
        api = FakeCloud()
        first = runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        second = runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        self.assertEqual(first['runs']['control']['status'], 'COMPLETED')
        self.assertTrue(second['baseline_statistics_match'])
        self.assertEqual((api.created, api.submitted), (1, 1))

    def test_candidate_requires_completed_matching_control(self):
        with self.assertRaisesRegex(ValueError, 'control'):
            runner.execute(self.spec_path, self.state_path, 'candidate', FakeCloud(), max_polls=1, poll_seconds=0)

    def test_result_parameter_mismatch_blocks_acceptance(self):
        api = FakeCloud()
        original = api.submit
        def wrong(*args):
            result = original(*args)
            api.result['parameterSet'] = {'checks': 'm2'}
            return result
        api.submit = wrong
        with self.assertRaisesRegex(ValueError, 'parameters'):
            runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)

    def test_ambiguous_submission_does_not_retry(self):
        api = FakeCloud()
        def timeout(*args):
            api.submitted += 1
            raise TimeoutError('response lost')
        api.submit = timeout
        with self.assertRaises(TimeoutError):
            runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        with self.assertRaisesRegex(RuntimeError, 'reconcile'):
            runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        self.assertEqual(api.submitted, 1)

    def test_result_statistics_failure_preserved(self):
        api = FakeCloud()
        original = api.submit
        def different(*args):
            result = original(*args)
            api.result['runtimeStatistics']['Net Profit'] = '$-900.00'
            return result
        api.submit = different
        result = runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        self.assertFalse(result['baseline_statistics_match'])
        self.assertEqual(result['runs']['control']['result']['runtimeStatistics']['Net Profit'], '$-900.00')
        with self.assertRaisesRegex(ValueError, 'control'):
            runner.execute(self.spec_path, self.state_path, 'candidate', api, max_polls=1, poll_seconds=0)

    def test_budget_yields_and_resumes_known_backtest(self):
        api = FakeCloud()
        original = api.submit
        def pending(*args):
            result = original(*args)
            api.result['completed'] = False
            api.result['progress'] = 0.5
            return result
        api.submit = pending
        state = runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        self.assertEqual(state['runs']['control']['status'], 'RUNNING')
        api.result['completed'], api.result['progress'] = True, 1
        state = runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        self.assertEqual(state['runs']['control']['status'], 'COMPLETED')
        self.assertEqual(api.submitted, 1)

    def test_unknown_reference_and_unresolved_parameter_rejected(self):
        self.spec['base_parameters']['rank_project'] = 'REQUIRED_RANK_PROJECT'
        with self.assertRaisesRegex(ValueError, 'unresolved'):
            runner.validate_spec(self.spec, self.root)

    def test_existing_lock_blocks_second_writer(self):
        Path(str(self.state_path) + '.lock').write_text('active')
        with self.assertRaises(FileExistsError):
            runner.execute(self.spec_path, self.state_path, 'control', FakeCloud(), max_polls=1, poll_seconds=0)

    def test_dataset_jobs_are_separate_from_single_parameter_trials(self):
        self.spec['kind'] = 'data_build'
        self.spec['variants']['candidate'] = {'first': '20260101', 'last': '20261218'}
        result = runner.validate_spec(self.spec, self.root)
        self.assertEqual(result['kind'], 'data_build')

    def test_missing_prerequisite_control_blocks_remote_creation(self):
        self.spec['prerequisite'] = {'state': 'original-state.json', 'plan_sha256': 'a'*64}
        self.spec_path.write_text(json.dumps(self.spec))
        api = FakeCloud()
        with self.assertRaisesRegex(ValueError, 'prerequisite'):
            runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        self.assertEqual(api.created, 0)

    def test_different_input_hashes_reject_candidate(self):
        self.spec['require_input_identity'] = True
        self.spec_path.write_text(json.dumps(self.spec))
        api = FakeCloud()
        runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        api.log_page = lambda *args: {'logs': ['PANELDATA|{"key":"rank/key","sha256":"'+'b'*64+'"}'], 'length': 1}
        with self.assertRaisesRegex(ValueError, 'input identities'):
            runner.execute(self.spec_path, self.state_path, 'candidate', api, max_polls=1, poll_seconds=0)

    def test_new_rank_placeholder_rejected(self):
        self.spec['base_parameters']['rank_project'] = '__NEW_RANK_PROJECT_ID__'
        with self.assertRaisesRegex(ValueError, 'unresolved'):
            runner.validate_spec(self.spec, self.root)

    def test_missing_ids_never_enable_duplicate_mutations(self):
        for action in ('create_project', 'compile', 'submit'):
            with self.subTest(action=action):
                state_path = self.root / (action + '.json')
                api = FakeCloud()
                calls = []
                def empty(*args):
                    calls.append(args)
                    return None
                setattr(api, action, empty)
                with self.assertRaisesRegex(RuntimeError, 'identifier'):
                    runner.execute(self.spec_path, state_path, 'control', api, max_polls=1, poll_seconds=0)
                with self.assertRaisesRegex(RuntimeError, 'reconcile'):
                    runner.execute(self.spec_path, state_path, 'control', api, max_polls=1, poll_seconds=0)
                self.assertEqual(len(calls), 1)

    def test_uploaded_text_is_the_validated_buffer(self):
        api = FakeCloud()
        original = api.create_project
        sent = []
        def mutate_after_validation(name):
            (self.root / 'main.py').write_text('changed after validation')
            return original(name)
        api.create_project = mutate_after_validation
        api.put_file = lambda project, name, content: sent.append(content)
        runner.execute(self.spec_path, self.state_path, 'control', api, max_polls=1, poll_seconds=0)
        self.assertEqual(sent, ['print("research")\n'])

    def test_nonfinite_statistics_never_pass(self):
        for value in ('NaN', 'Infinity', '-Infinity'):
            with self.subTest(value=value):
                self.assertFalse(runner.statistics_match({'Net Profit': value}, {'Net Profit': value}))

    def test_missing_expected_input_key_blocks_control(self):
        self.spec.update(require_input_identity=True, expected_input_keys=['rank/key', 'membership/key'])
        self.spec_path.write_text(json.dumps(self.spec))
        with self.assertRaisesRegex(ValueError, 'expected keys'):
            runner.execute(self.spec_path, self.state_path, 'control', FakeCloud(), max_polls=1, poll_seconds=0)


if __name__ == '__main__':
    unittest.main()
