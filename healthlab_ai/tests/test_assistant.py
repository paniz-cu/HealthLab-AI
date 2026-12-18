import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import database
from app.assistant import get_answer, init_knowledge, normalize

class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=patch.object(database,"DB_PATH",Path(self.temp.name)/"test.db")
        self.db.start()
        database.init_db()
        init_knowledge()
    def tearDown(self):
        self.db.stop()
        self.temp.cleanup()
    def test_keywords(self):
        for question,topic in [
            ("قند خونم بالاست","sugar"),("چربی خون چیست؟","cholesterol"),
            ("هموگلوبین پایین یعنی چی؟","anemia"),("ALT بالاست","liver"),
            ("کلیه چیست","kidney"),("TSH چیست","thyroid"),("پلاکتم پایینه","platelets"),
            ("گلبول سفید","wbc"),("CBC چیست","cbc")
        ]:
            with self.subTest(question=question):
                self.assertEqual(get_answer(question)["topic"],topic)
    def test_fallback_followup_urgent(self):
        self.assertEqual(get_answer("وضع هوا چطور است")["topic"],"unknown")
        self.assertEqual(get_answer("قند و کبد")["topic"],"unknown")
        self.assertEqual(get_answer("چیکار کنم","sugar")["topic"],"sugar")
        self.assertEqual(get_answer("تنگی نفس شدید و قند بالا")["topic"],"urgent")
        self.assertEqual(normalize("كم‌خوني"),"کم خونی")
    def test_tfidf_typo(self):
        self.assertEqual(get_answer("پلاکتت خون چیه")["topic"],"platelets")
        # No literal keyword match: char-gram similarity.
        self.assertEqual(get_answer("پلاکت", "")["topic"],"platelets")
