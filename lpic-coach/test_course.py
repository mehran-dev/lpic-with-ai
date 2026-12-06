"""Run with: python3 -m unittest discover -s lpic-coach -p 'test_*.py'."""
import json
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import course
import server


class CourseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data_patch = patch.object(course, "DATA", Path(self.tmp.name) / "answers.json")
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.stage = course.STAGES[0]
        self.id = self.stage["id"]
        self.answers = {q["id"]: {"choice": q["correct"], "reason": "دلیل فارسی", "confidence": "sure"}
                        for q in self.stage["questions"]}

    def submit(self):
        return course.update({"stage_id": self.id, "answers": self.answers}, "submit")

    def test_questions_have_no_solutions_before_submission(self):
        public = course.public_state()
        self.assertEqual(len(public["stage"]["questions"]), 10)
        for q in public["stage"]["questions"]:
            self.assertNotIn("correct", q)
            self.assertNotIn("concept", q)
            self.assertNotIn("example", q)

    def test_draft_roundtrip_and_evaluation(self):
        self.answers["q01"]["choice"] = -1
        course.update({"stage_id": self.id, "answers": self.answers}, "draft")
        self.assertNotIn("result", course.public_state()["record"])
        result = self.submit()["record"]["result"]
        self.assertEqual(result["score"], 9)
        self.assertEqual(result["weak_topics"], ["مسیر و فایل"])
        self.assertEqual(result["reviews"][0]["answer"]["reason"], "دلیل فارسی")
        on_disk = json.loads(course.DATA.read_text())
        self.assertEqual(on_disk["stages"][self.id]["result"]["score"], 9)
        self.assertEqual(course.public_state()["record"]["result"], result)
        with self.assertRaises(ValueError):
            self.submit()

    def test_feedback_requires_result_and_valid_fields(self):
        payload = dict(stage_id=self.id, difficulty="hard", pace="slower", clarity="mixed", comment="مثال بیشتر")
        with self.assertRaises(ValueError):
            course.update(payload, "feedback")
        self.submit()
        with self.assertRaises(ValueError):
            course.update({**payload, "pace": "invalid"}, "feedback")
        result = course.update(payload, "feedback")
        self.assertEqual(result["record"]["feedback"]["comment"], "مثال بیشتر")
        self.assertTrue(result["history"][0]["feedback_received"])

    def test_submission_requires_exactly_ten_valid_answers(self):
        invalid = [None, [], {}, {**self.answers, "q99": {"choice": 0}},
                   {**self.answers, "q01": {"choice": True}},
                   {**self.answers, "q01": {"choice": 4}},
                   {**self.answers, "q01": {"choice": 0, "confidence": []}}]
        for answers in invalid:
            with self.subTest(answers=answers), self.assertRaises(ValueError):
                course.update({"stage_id": self.id, "answers": answers}, "submit")
        self.assertFalse(course.DATA.exists())

    def test_future_stage_waits_for_feedback(self):
        next_stage = {**self.stage, "id": "next-stage", "title": "آزمون بعد"}
        with patch.object(course, "STAGES", [self.stage, next_stage]):
            self.submit()
            self.assertEqual(course.public_state()["stage"]["id"], self.id)
            result = course.update(dict(stage_id=self.id, difficulty="right", pace="same", clarity="clear"), "feedback")
            self.assertEqual(result["stage"]["id"], self.id)
            self.assertEqual(course.public_state()["stage"]["id"], "next-stage")
            with self.assertRaises(ValueError):
                self.submit()

    def test_http_handler_accepts_ten_long_persian_answers(self):
        answers = {key: {**value, "reason": "د" * 2000} for key, value in self.answers.items()}
        body = json.dumps({"stage_id": self.id, "answers": answers}, ensure_ascii=False).encode()
        self.assertGreater(len(body), 32768)
        handler = server.Handler.__new__(server.Handler)
        handler.path = "/api/course/submit"
        handler.headers = {"Content-Length": str(len(body))}
        handler.rfile = BytesIO(body)
        responses = []
        handler.send_json = lambda status, value: responses.append((status, value))
        handler.do_POST()
        self.assertEqual(responses[0][0], 200)
        self.assertEqual(responses[0][1]["record"]["result"]["score"], 10)

    def answer(self, q, **fields):
        return course.update({"stage_id": self.id, "question_id": q["id"],
                              "answer": {"choice": q["correct"], **fields}}, "answer")

    def test_self_assessment_is_optional_and_independent(self):
        q = self.stage["questions"][0]
        for answer, expected in [({"choice": 0}, None), ({"choice": -1}, "weak"),
                                 ({"choice": -1, "feeling": None}, None),
                                 ({"choice": 0, "feeling": "know"}, "know"),
                                 ({"choice": 0, "feeling": "weak"}, "weak")]:
            with self.subTest(answer=answer):
                result = course.validate_answers(self.stage, {q["id"]: answer})
                self.assertEqual(result[q["id"]]["feeling"], expected)
        for invalid in [True, [], {}, "sure", 1]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                course.validate_answers(self.stage, {q["id"]: {"choice": 0, "feeling": invalid}})

    def test_immediate_review_only_reveals_answered_question(self):
        q = self.stage["questions"][0]
        state = self.answer(q, feeling=None, reason="کنجکاوم")
        self.assertEqual(list(state["record"]["revealed"]), [q["id"]])
        self.assertEqual(state["record"]["revealed"][q["id"]]["correct"], q["correct"])
        self.assertNotIn("result", state["record"])
        self.assertNotIn("correct", state["stage"]["questions"][1])
        self.assertEqual(self.answer(q, feeling=None, reason="کنجکاوم"), state)
        with self.assertRaises(ValueError):
            self.answer(q, choice=-1)
        # A draft or bulk submission cannot replace the original prediction either.
        with self.assertRaises(ValueError):
            course.update({"stage_id": self.id, "answers": {q["id"]: {"choice": -1}}}, "draft")

    def test_tenth_answer_writes_report_and_preserves_score(self):
        for i, q in enumerate(self.stage["questions"]):
            state = self.answer(q, feeling="weak" if i % 2 else None)
        self.assertEqual(state["record"]["result"]["score"], 10)
        report_path = course.DATA.parent / "reports" / f"{self.id}.json"
        report = json.loads(report_path.read_text())
        self.assertEqual(report, state["record"]["report"])
        self.assertEqual(report["source"], "automatic")
        self.assertEqual(len(report["evidence"]), 10)
        self.assertEqual(len(state["record"]["revealed"]), 10)
        self.assertEqual(course.public_state()["record"]["result"]["score"], 10)

    def test_mentor_report_unlocks_next_stage_without_fabricated_feedback(self):
        self.submit()
        data = course.read_progress()
        data["stages"][self.id]["result"]["mentor_review"] = "reviewed"
        course.write_progress(data)
        self.assertEqual(course.public_state()["stage"]["id"], "gallery-02")
        previous = course.public_state(self.id)
        self.assertEqual(previous["record"]["result"]["score"], 10)
        self.assertNotIn("feedback", previous["record"])
        # Feedback for a previous stage remains editable after advancing.
        state = course.update({"stage_id": self.id, "comment": "سناریو بیشتر"}, "feedback")
        self.assertEqual(state["record"]["feedback"]["comment"], "سناریو بیشتر")

    def test_every_stage_contains_ten_valid_questions(self):
        for stage in course.STAGES:
            self.assertEqual(len(stage["questions"]), 10)
            self.assertEqual(len({q["id"] for q in stage["questions"]}), 10)
            for q in stage["questions"]:
                self.assertEqual(len(q["options"]), 4)
                self.assertIn(q["correct"], range(4))


if __name__ == "__main__":
    unittest.main()
