import sys, unittest
sys.path.insert(0, '.')
from app import sign_jwt, verify_jwt, validate_task

class TestAuthAndValidation(unittest.TestCase):
    def test_jwt_round_trip(self):
        token = sign_jwt({'sub': 'demo@example.com'})
        self.assertEqual(verify_jwt(token)['sub'], 'demo@example.com')

    def test_tampered_jwt_rejected(self):
        token = sign_jwt({'sub': 'demo@example.com'})
        self.assertIsNone(verify_jwt(token[:-2] + 'xx'))

    def test_valid_task(self):
        self.assertEqual(validate_task({'title': 'Learn APIs', 'priority': 'high'}), [])

    def test_invalid_task(self):
        errors = validate_task({'title': 'x', 'priority': 'urgent', 'done': 'yes'})
        self.assertEqual(len(errors), 3)

if __name__ == '__main__':
    unittest.main()
# Run: python -m unittest tests/test_app.py
