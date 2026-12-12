"""Exercise persistence and review gates; never run lab setup commands."""
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import practice
import server


class PracticeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.patch = patch.object(practice, 'DATA', Path(self.tmp.name) / 'progress.json')
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.id = practice.EXERCISES[0]['id']

    def submit(self, **fields):
        return practice.submit({'exercise_id': self.id, 'text': 'getfacl output؛ اینجا گیر کردم', **fields})

    def test_self_report_does_not_unlock_next_exercise(self):
        state = self.submit(status='done', feeling='know', engaging='yes')
        self.assertEqual(state['exercise']['id'], self.id)
        self.assertEqual(state['record']['report']['decision'], 'pending')
        self.assertEqual(state['record']['attempts'][0]['review'], 'pending')
        self.assertNotIn('score', state['record']['report'])

    def test_roundtrip_preserves_all_attempts_and_reports(self):
        first = self.submit()['record']['attempts'][0]
        practice.review_attempt(self.id, first['id'], 'output نشان می‌دهد ACL mask محدود است.', 'getfacl را بفرست.', 'retry')
        second = self.submit(text='اجرای دوباره و output تازه')['record']
        self.assertEqual(len(second['attempts']), 2)
        self.assertEqual(second['attempts'][0]['report']['decision'], 'retry')
        self.assertEqual(second['attempts'][1]['report']['decision'], 'pending')
        self.assertNotEqual(second['attempts'][0]['id'], second['attempts'][1]['id'])
        self.assertEqual(practice.read_data()['exercises'][self.id]['attempts'], second['attempts'])
        report = json.loads((practice.DATA.parent / 'reports' / f'{self.id}.json').read_text())
        self.assertEqual(report['latest']['decision'], 'pending')
        self.assertEqual(report['attempts'][0]['report']['decision'], 'retry')

    def test_only_latest_review_verifies_without_blocking_browsing(self):
        first = self.submit()['record']['attempts'][0]
        second = self.submit()['record']['attempts'][1]
        state = practice.review_attempt(self.id, first['id'], 'output قدیمی درست بود.', 'Dockerfile', 'completed')
        self.assertEqual(state['exercise']['id'], self.id)
        state = practice.review_attempt(self.id, second['id'], 'owner و ACL و تست‌ها درست‌اند.', 'Dockerfile non-root', 'completed')
        self.assertEqual(state['exercise']['id'], self.id)
        self.assertEqual(state['status'], 'verified')
        self.assertEqual(practice.public_state()['recommended_id'], 'lab-002')
        self.assertEqual(state['history'][0]['report']['source'], 'coach')

    def test_optional_feeling_stays_neutral(self):
        attempt = self.submit()['record']['attempts'][0]
        self.assertIsNone(attempt['feeling'])
        self.assertEqual(attempt['status'], '')
        self.assertEqual(attempt['engaging'], '')

    def test_invalid_submissions_do_not_write(self):
        for fields in [{'text': 4}, {'text': 'x' * 16001},
                       {'feeling': []}, {'status': {}}, {'engaging': True},
                       {'exercise_id': 'unknown-exercise'}]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.submit(**fields)
        self.assertFalse(practice.DATA.exists())

    def test_open_only_starts_unstarted_exercises(self):
        state = practice.open_exercise()
        self.assertEqual(state['exercise']['id'], self.id)
        self.assertEqual(state['status'], 'in_progress')
        self.assertEqual(practice.open_exercise(self.id)['record'], state['record'])

        for status in ('blocked', 'done'):
            practice.set_status({'exercise_id': self.id, 'status': status})
            self.assertEqual(practice.open_exercise(self.id)['status'], status)

        attempt = self.submit(status='done')['record']['attempts'][0]
        practice.review_attempt(self.id, attempt['id'], 'خروجی درست است.', 'تمرین بعدی', 'completed')
        self.assertEqual(practice.open_exercise(self.id)['status'], 'verified')

    def test_blank_submission_saves_status_and_preserves_coach_evidence(self):
        practice.open_exercise(self.id)
        state = practice.submit({'exercise_id': self.id, 'status': 'done', 'feeling': 'know'})
        self.assertEqual(state['status'], 'done')
        self.assertEqual(state['catalog'][0]['feeling'], 'know')
        self.assertFalse(state['record']['attempts'])
        self.assertFalse(state['catalog'][0]['pending_review'])

        before = self.submit(status='blocked')['record']
        state = self.submit(text='  ', status='done')
        self.assertEqual(state['status'], 'done')
        self.assertEqual(state['record']['attempts'], before['attempts'])
        self.assertEqual(state['record']['report'], before['report'])

    def test_http_submission_dispatches_to_practice(self):
        payload = {'exercise_id': self.id, 'text': 'نتوانستم؛ Permission denied'}
        body = json.dumps(payload).encode()
        handler = server.Handler.__new__(server.Handler)
        handler.path = '/api/practice/attempt'
        handler.headers = {'Content-Length': str(len(body))}
        handler.rfile = BytesIO(body)
        responses = []
        handler.send_json = lambda status, value: responses.append((status, value))
        handler.do_POST()
        self.assertEqual(responses[0][0], 200)
        self.assertEqual(responses[0][1]['record']['attempts'][0]['text'], payload['text'])

    def test_curriculum_maps_all_active_objectives_in_ninety_days(self):
        rows = practice.EXERCISES
        self.assertEqual([e['day'] for e in rows], list(range(1, 91)))
        self.assertEqual(len({e['id'] for e in rows}), 90)
        expected = {o['id'] for o in practice.OBJECTIVES}
        self.assertEqual(len(expected), 83)
        self.assertNotIn('104.4', expected)
        self.assertEqual({o for e in rows for o in e['objectives']}, expected)
        for exercise in rows:
            self.assertTrue(exercise['tasks'])
            self.assertTrue(any(t['code'] for t in exercise['tips']))
            self.assertEqual(exercise['minutes'], 20)
            for prerequisite in exercise['requires']:
                self.assertLess(practice.ALL_EXERCISES[prerequisite]['day'], exercise['day'])

    def test_browsing_future_days_and_completion_are_independent_of_review(self):
        state = practice.public_state('lab-090')
        self.assertEqual(state['exercise']['day'], 90)
        self.assertEqual(len(state['catalog']), 90)
        state = practice.set_status({'exercise_id': 'lab-090', 'status': 'done'})
        self.assertEqual(state['summary']['done'], 1)
        self.assertEqual(state['summary']['verified'], 0)
        self.assertEqual(state['status'], 'done')
        self.assertEqual(practice.public_state('lab-090')['status'], 'done')
        self.assertFalse(state['record'].get('attempts'))
        state = practice.set_status({'exercise_id': 'lab-090', 'status': 'not_started'})
        self.assertEqual(state['summary']['done'], 0)
        with self.assertRaises(ValueError):
            practice.set_status({'exercise_id': 'lab-090', 'status': 'verified'})

    def test_legacy_submissions_are_preserved(self):
        legacy = practice.LEGACY_EXERCISES[0]['id']
        state = practice.submit({'exercise_id': legacy, 'text': 'legacy output'})
        self.assertEqual(state['exercise']['id'], legacy)
        self.assertEqual(practice.read_data()['exercises'][legacy]['attempts'][0]['text'], 'legacy output')
        self.assertEqual(practice.public_state()['summary']['done'], 0)


if __name__ == '__main__':
    unittest.main()
