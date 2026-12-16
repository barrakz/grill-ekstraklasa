
from django.urls import reverse
from rest_framework.test import APITestCase
from django.contrib.auth.models import User

class RegistrationTestCase(APITestCase):
    def test_register_user(self):
        url = reverse('register_user')
        data = {
            'username': 'nowyuzytkownik',
            'password': 'tajnehaslo',
            'email': 'nowy@example.com'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertIn('token', response.data)
        self.assertFalse(response.data['is_staff'])
        self.assertTrue(User.objects.filter(username='nowyuzytkownik').exists())


class LoginTestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='staffuser',
            password='tajnehaslo',
            is_staff=True,
        )

    def test_login_returns_staff_flag(self):
        url = reverse('api_token_auth')
        response = self.client.post(
            url,
            {'username': 'staffuser', 'password': 'tajnehaslo'},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['is_staff'])


class AiCommentRepliesFlagTestCase(APITestCase):
    """Odpowiedzi AI są wyłączone, dopóki flaga i klucz nie są ustawione."""

    def test_disabled_by_flag_returns_empty_text(self):
        from unittest import mock

        from django.test import override_settings

        from core import ai

        with override_settings(AI_COMMENT_REPLIES_ENABLED=False, GEMINI_API_KEY="klucz"):
            with mock.patch("google.genai.Client") as client:
                self.assertEqual(ai.generate_comment_response("Słabo", "Gracz", "kibic"), "")
                client.assert_not_called()

    def test_enabled_without_key_returns_empty_text(self):
        from django.test import override_settings

        from core import ai

        with override_settings(AI_COMMENT_REPLIES_ENABLED=True, GEMINI_API_KEY=""):
            self.assertFalse(ai.ai_replies_enabled())
            self.assertEqual(ai.generate_comment_response("Słabo", "Gracz", "kibic"), "")
