"""
    Author: Mihajlo Sićović (2023/0029)

    Django unit tests for the `auth_views` controllers.
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from app.models import BlockList


class ShowRegisterViewTests(TestCase):

    def setUp(self):
        self.url = reverse("register")

    def _valid_payload(self, **overrides):
        payload = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "StrongPass123!",
            "confirmpass": "StrongPass123!",
        }
        payload.update(overrides)
        return payload

    # ---- authenticated-user redirect branches ---------------------------

    def test_authenticated_superuser_redirected_to_admin_users(self):
        superuser = User.objects.create_superuser(
            username="admin", email="admin@example.com", password="AdminPass123!"
        )
        self.client.force_login(superuser)

        response = self.client.get(self.url)

        self.assertRedirects(
            response, reverse("admin_users"), fetch_redirect_response=False
        )

    def test_authenticated_regular_user_redirected_to_dashboard(self):
        regular_user = User.objects.create_user(
            username="regular", email="regular@example.com", password="UserPass123!"
        )
        self.client.force_login(regular_user)

        response = self.client.get(self.url)

        self.assertRedirects(
            response, reverse("dashboard"), fetch_redirect_response=False
        )

    def test_authenticated_user_redirect_ignores_post_data(self):
        # Even if an authenticated user POSTs registration data, they should
        # be redirected before any of the POST-handling logic runs.
        regular_user = User.objects.create_user(
            username="regular2", email="regular2@example.com", password="UserPass123!"
        )
        self.client.force_login(regular_user)

        response = self.client.post(self.url, self._valid_payload())

        self.assertRedirects(
            response, reverse("dashboard"), fetch_redirect_response=False
        )
        self.assertFalse(User.objects.filter(username="newuser").exists())

    # ---- anonymous GET ---------------------------------------------------

    def test_get_renders_registration_form(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "register.html")
        self.assertNotIn("error", response.context or {})

    # ---- POST validation branches ----------------------------------------

    def test_post_missing_username_shows_error(self):
        response = self.client.post(self.url, self._valid_payload(username=""))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "register.html")
        self.assertEqual(response.context["error"], "All fields are required")

    def test_post_missing_email_shows_error(self):
        response = self.client.post(self.url, self._valid_payload(email=""))

        self.assertEqual(response.context["error"], "All fields are required")

    def test_post_missing_password_shows_error(self):
        response = self.client.post(self.url, self._valid_payload(password=""))

        self.assertEqual(response.context["error"], "All fields are required")

    def test_post_missing_confirmpass_shows_error(self):
        response = self.client.post(self.url, self._valid_payload(confirmpass=""))

        self.assertEqual(response.context["error"], "All fields are required")

    def test_post_invalid_email_shows_error(self):
        response = self.client.post(self.url, self._valid_payload(email="not-an-email"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["error"], "Invalid email format")

    def test_post_password_mismatch_shows_error(self):
        response = self.client.post(
            self.url,
            self._valid_payload(password="StrongPass123!", confirmpass="Different123!"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["error"], "Passwords do not match")

    def test_post_weak_password_shows_validation_error(self):
        response = self.client.post(
            self.url,
            self._valid_payload(password="123", confirmpass="123"),
        )

        self.assertEqual(response.status_code, 200)
        # Exact wording depends on AUTH_PASSWORD_VALIDATORS config; just
        # confirm an error came back and no user was created.
        self.assertTrue(response.context["error"])
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_post_existing_username_shows_error(self):
        User.objects.create_user(
            username="newuser", email="someoneelse@example.com", password="OtherPass123!"
        )

        response = self.client.post(self.url, self._valid_payload())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["error"], "Username already exists")

    def test_post_existing_email_shows_error(self):
        User.objects.create_user(
            username="someoneelse", email="newuser@example.com", password="OtherPass123!"
        )

        response = self.client.post(self.url, self._valid_payload())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["error"], "Email already exists")

    def test_post_blocked_email_shows_error(self):
        BlockList.objects.create(username="user", email="newuser@example.com")

        response = self.client.post(self.url, self._valid_payload())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["error"], "This email is blocked")

    # ---- successful registration -----------------------------------------

    def test_post_valid_data_creates_user_and_redirects_to_index(self):
        response = self.client.post(self.url, self._valid_payload())

        self.assertRedirects(response, reverse("index"), fetch_redirect_response=False)

        user = User.objects.get(username="newuser")
        self.assertEqual(user.email, "newuser@example.com")
        self.assertTrue(user.check_password("StrongPass123!"))

    def test_post_valid_data_does_not_leak_password_in_db(self):
        self.client.post(self.url, self._valid_payload())

        user = User.objects.get(username="newuser")
        # Password should be hashed, never stored in plaintext.
        self.assertNotEqual(user.password, "StrongPass123!")


class ShowIndexViewTests(TestCase):

    def setUp(self):
        self.url = reverse("index")

        self.normal_user = User.objects.create_user(
            username="john",
            password="password123"
        )

        self.superuser = User.objects.create_superuser(
            username="admin",
            password="admin123"
        )

    def test_get_request_renders_index_page(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "index.html")

    def test_authenticated_normal_user_redirects_to_dashboard(self):
        self.client.login(
            username="john",
            password="password123"
        )

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("dashboard"))

    def test_authenticated_superuser_redirects_to_admin_users(self):
        self.client.login(
            username="admin",
            password="admin123"
        )

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("admin_users"))

    def test_post_without_username_returns_error(self):
        response = self.client.post(self.url, {
            "username": "",
            "password": "password123"
        })

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "index.html")
        self.assertContains(response, "All fields are required")

    def test_post_without_password_returns_error(self):
        response = self.client.post(self.url, {
            "username": "john",
            "password": ""
        })

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "index.html")
        self.assertContains(response, "All fields are required")

    def test_login_with_nonexistent_username_returns_error(self):
        response = self.client.post(self.url, {
            "username": "doesnotexist",
            "password": "password123"
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "User with this username does not exist"
        )

    def test_login_with_incorrect_password_returns_error(self):
        response = self.client.post(self.url, {
            "username": "john",
            "password": "wrongpassword"
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Incorrect password")

    def test_normal_user_login_redirects_to_dashboard(self):
        response = self.client.post(self.url, {
            "username": "john",
            "password": "password123"
        })

        self.assertRedirects(response, reverse("dashboard"))

        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertEqual(
            response.wsgi_request.user.username,
            "john"
        )

    def test_superuser_login_redirects_to_admin_users(self):
        response = self.client.post(self.url, {
            "username": "admin",
            "password": "admin123"
        })

        self.assertRedirects(response, reverse("admin_users"))

        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertTrue(response.wsgi_request.user.is_superuser)


class ShowLogoutViewTests(TestCase):

    def setUp(self):
        self.url = reverse("logout")

        self.user = User.objects.create_user(
            username="john",
            password="password123"
        )

    def test_authenticated_user_is_logged_out_and_redirected(self):
        self.client.login(
            username="john",
            password="password123"
        )

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("index"))

        # User should no longer be authenticated
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_anonymous_user_is_redirected_to_index(self):
        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("index"))

        # Still anonymous
        self.assertFalse(response.wsgi_request.user.is_authenticated)