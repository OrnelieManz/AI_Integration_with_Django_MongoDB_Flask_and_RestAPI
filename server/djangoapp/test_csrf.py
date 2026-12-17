from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


class CsrfFlowTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.credentials = {"userName": "reviewer", "password": "test-password"}

    def csrf_token(self):
        response = self.client.get(reverse("djangoapp:csrf"))
        self.assertEqual(response.status_code, 200)
        return response.cookies["csrftoken"].value

    def post(self, endpoint, data=None, **headers):
        return self.client.post(
            reverse(f"djangoapp:{endpoint}"),
            data or {},
            content_type="application/json",
            **headers,
        )

    def test_writes_require_csrf(self):
        for endpoint in ("login", "register", "add_review", "logout"):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.post(endpoint).status_code, 403)

    def test_registration_and_token_rotation(self):
        token = self.csrf_token()
        response = self.post(
            "register",
            {**self.credentials, "firstName": "Test", "lastName": "User",
             "email": "reviewer@example.test"},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.json()["status"], "Authenticated")
        new_token = response.cookies["csrftoken"].value
        self.assertNotEqual(token, new_token)
        self.assertEqual(self.post("logout", HTTP_X_CSRFTOKEN=token).status_code, 403)

    def test_login_review_and_post_only_logout(self):
        get_user_model().objects.create_user(
            username=self.credentials["userName"], password=self.credentials["password"]
        )
        token = self.csrf_token()
        denied = self.post(
            "login", self.credentials, HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN="https://untrusted.example",
        )
        self.assertEqual(denied.status_code, 403)
        authenticated = self.post("login", self.credentials, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(authenticated.json()["status"], "Authenticated")
        token = authenticated.cookies["csrftoken"].value

        logout = reverse("djangoapp:logout")
        self.assertEqual(self.client.get(logout).status_code, 405)
        with patch("djangoapp.views.post_review", return_value={}) as save_review:
            review = {"review": "A synthetic review"}
            response = self.post("add_review", review, HTTP_X_CSRFTOKEN=token)
            self.assertEqual(response.json()["status"], 200)
            save_review.assert_called_once_with(
                {**review, "name": self.credentials["userName"]}
            )
        self.assertEqual(self.post("logout", HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_review_uses_session_username_when_payload_includes_name(self):
        user = get_user_model().objects.create_user(username="signed-in-reviewer")
        self.client.force_login(user)
        token = self.csrf_token()
        with patch("djangoapp.views.post_review", return_value={}) as save_review:
            response = self.post(
                "add_review", {"review": "A synthetic review", "name": "other-user"},
                HTTP_X_CSRFTOKEN=token,
            )
        self.assertEqual(response.json()["status"], 200)
        save_review.assert_called_once_with(
            {"review": "A synthetic review", "name": user.get_username()}
        )

    def test_signed_out_review_never_reaches_review_service(self):
        token = self.csrf_token()
        with patch("djangoapp.views.post_review") as save_review:
            response = self.post(
                "add_review", {"review": "A synthetic review"}, HTTP_X_CSRFTOKEN=token
            )
        self.assertEqual(response.json()["status"], 403)
        save_review.assert_not_called()

    def test_home_renders_a_csrf_protected_logout_form(self):
        response = self.client.get("/")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, f'action="{reverse("djangoapp:logout")}"')
        token = response.cookies["csrftoken"].value
        logged_out = self.client.post(
            reverse("djangoapp:logout"), {"csrfmiddlewaretoken": token}
        )
        self.assertEqual(logged_out.status_code, 200)
