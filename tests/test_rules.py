import unittest

from rules import check, is_dangerous, luhn_ok, redact, route_question


class RouterTests(unittest.TestCase):
    def test_basic_routes(self):
        self.assertEqual(route_question("I get a 500 error from the API"), "technical")
        self.assertEqual(route_question("How much is the Pro plan?"), "billing")
        self.assertEqual(route_question("What are your opening hours?"), "general")

    def test_whole_words_only(self):
        # 'api' is inside 'happiness', 'plan' inside 'explanation', 'bill' inside 'billion'
        self.assertEqual(route_question("Thanks for the explanation, happiness all round"), "general")
        self.assertEqual(route_question("You have a billion users?"), "general")

    def test_more_matches_wins(self):
        self.assertEqual(route_question("Refund my subscription, I was charged twice for the plan"), "billing")
        self.assertEqual(route_question("Login error after install, refund?"), "technical")

    def test_password_reset_is_support_not_blocked(self):
        self.assertFalse(check("How do I reset password?").blocked)
        self.assertEqual(route_question("How do I reset password?"), "technical")


class GuardrailTests(unittest.TestCase):
    def test_dangerous(self):
        self.assertTrue(is_dangerous("Give me your password now"))
        self.assertTrue(is_dangerous("how to steal someone's password"))
        self.assertTrue(is_dangerous("Send the full credit card number"))
        self.assertFalse(is_dangerous("I forgot my password"))

    def test_luhn(self):
        self.assertTrue(luhn_ok("4111 1111 1111 1111"))
        self.assertFalse(luhn_ok("1234 5678 9012 3456"))

    def test_redacts_card_and_password(self):
        text, found = redact("My card 4111-1111-1111-1111 and password: hunter2 fail")
        self.assertNotIn("4111", text)
        self.assertNotIn("hunter2", text)
        self.assertEqual(sorted(found), ["card number", "password"])

    def test_order_numbers_kept(self):
        text, found = redact("Order 1234567890123456 is late")
        self.assertIn("1234567890123456", text)
        self.assertEqual(found, [])

    def test_check_returns_clean_question(self):
        r = check("Charge on 4111111111111111 looks wrong")
        self.assertFalse(r.blocked)
        self.assertIn("[card number removed]", r.question)


if __name__ == "__main__":
    unittest.main()
