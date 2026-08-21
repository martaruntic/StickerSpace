"""
    Author: Dušica Tasić (2023/0429)

    Django unit tests for the 'search_profiles' controller.
"""

from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()

SEARCH_URL = "/api/search-profiles/"


class SearchProfilesViewTests(TestCase):

    def setUp(self):
        self.me = User.objects.create_user(username="dusica", password="testpass123")
        self.client.force_login(self.me)

        self.user_mihajlo = User.objects.create_user(username="mihajlo", password="x")
        self.user_sofija = User.objects.create_user(username="sofija", password="x")
        self.user_marta = User.objects.create_user(username="marta", password="x")
        self.staff_user = User.objects.create_user(
            username="admin_mika", password="x", is_staff=True
        )

    def search(self, query):
        return self.client.get(SEARCH_URL, {"q": query})

    # -- Authentication ----------------------------------------------

    def test_requires_login(self):
        self.client.logout()
        response = self.search("mihajlo")
        self.assertEqual(response.status_code, 302)  # redirect to login

    # -- Basic search -------------------------------------------

    def test_empty_query_returns_empty_list(self):
        response = self.search("")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["users"], [])

    def test_missing_query_param_returns_empty_list(self):
        response = self.client.get(SEARCH_URL)
        self.assertEqual(response.json()["users"], [])

    def test_finds_matching_username(self):
        response = self.search("mihajlo")
        usernames = [u["username"] for u in response.json()["users"]]
        self.assertIn("mihajlo", usernames)

    def test_partial_substring_match(self):
        response = self.search("mih")
        usernames = [u["username"] for u in response.json()["users"]]
        self.assertIn("mihajlo", usernames)

    def test_case_insensitive_match(self):
        response = self.search("MIHAJLO")
        usernames = [u["username"] for u in response.json()["users"]]
        self.assertIn("mihajlo", usernames)

    def test_no_match_returns_empty_list(self):
        response = self.search("nepostojeci_user_xyz")
        self.assertEqual(response.json()["users"], [])

    def test_query_with_no_substring_hit_excludes_unrelated_users(self):
        response = self.search("sofi")
        usernames = [u["username"] for u in response.json()["users"]]
        self.assertIn("sofija", usernames)
        self.assertNotIn("mihajlo", usernames)
        self.assertNotIn("marta", usernames)

    # -- Exclusions (self / staff) --------------------------------

    def test_excludes_self_from_results(self):
        response = self.search("dusica")
        usernames = [u["username"] for u in response.json()["users"]]
        self.assertNotIn("dusica", usernames)

    def test_excludes_staff_users(self):
        response = self.search("admin")
        usernames = [u["username"] for u in response.json()["users"]]
        self.assertNotIn("admin_mika", usernames)

    def test_self_excluded_even_when_query_matches_substring_of_others(self):
        # 'dusica' must not appear even when the substring also matches another name
        User.objects.create_user(username="dusica2", password="x")
        response = self.search("dusica")
        usernames = [u["username"] for u in response.json()["users"]]
        self.assertNotIn("dusica", usernames)
        self.assertIn("dusica2", usernames)

    # -- Response structure ------------------------------------------

    def test_response_contains_only_username_field(self):
        response = self.search("mihajlo")
        user_entry = response.json()["users"][0]
        self.assertEqual(set(user_entry.keys()), {"username"})

    # -- Result limit ----------------------------------------------

    def test_results_capped_at_200(self):
        User.objects.bulk_create([
            User(username=f"testuser{i}") for i in range(250)
        ])
        response = self.search("testuser")
        self.assertEqual(len(response.json()["users"]), 200)