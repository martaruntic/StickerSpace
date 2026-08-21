"""
    Author: Mihajlo Sićović (2023/0029)

    Django unit tests for the `guest_views` controllers.
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from datetime import timedelta
from django.utils import timezone
from app.models import Leaderboard, Collection, Sticker


class ShowGuestDashboardTests(TestCase):
    def setUp(self):
        self.url = reverse("guest_dashboard")

    def test_anonymous_user_sees_guest_dashboard(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "guest/dashboard.html")

    def test_regular_authenticated_user_redirects_to_dashboard(self):
        user = User.objects.create_user(
            username="regular_user",
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("dashboard"))

    def test_superuser_redirects_to_admin_users(self):
        superuser = User.objects.create_superuser(
            username="admin_user",
            password="test-password",
            email="admin@example.com",
        )
        self.client.force_login(superuser)

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("admin_users"))


class ShowGuestLeaderboardTests(TestCase):
    def setUp(self):
        self.url = reverse("guest_leaderboard")

        self.entry_user = User.objects.create_user(
            username="leaderboard_user",
            password="test-password",
        )

    def create_leaderboard_entry(self, score, finished_at, difficulty="normal"):
        return Leaderboard.objects.create(
            score=score,
            finished_at=finished_at,
            iduser=self.entry_user,
            difficulty=difficulty,
        )

    # --- Redirect behavior for authenticated users ---

    def test_regular_authenticated_user_redirects_to_dashboard(self):
        user = User.objects.create_user(
            username="regular_user",
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("dashboard"))

    def test_superuser_redirects_to_admin_users(self):
        superuser = User.objects.create_superuser(
            username="admin_user",
            email="admin@example.com",
            password="test-password",
        )
        self.client.force_login(superuser)

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("admin_users"))

    # --- Default (anonymous) behavior ---

    def test_anonymous_user_sees_leaderboard_with_default_all_period(self):
        older_entry = self.create_leaderboard_entry(
            score=50,
            finished_at=timezone.now() - timedelta(days=30),
        )
        newer_entry = self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now() - timedelta(days=1),
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "guest/leaderboard.html")
        self.assertEqual(response.context["period"], "all")
        self.assertEqual(
            list(response.context["leaderboard"]),
            [newer_entry, older_entry],
        )

    def test_default_difficulty_is_normal(self):
        response = self.client.get(self.url)

        self.assertEqual(response.context["difficulty"], "normal")

    # --- Period filtering ---

    def test_today_period_shows_only_entries_finished_today(self):
        today_entry = self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now(),
        )
        yesterday_entry = self.create_leaderboard_entry(
            score=200,
            finished_at=timezone.now() - timedelta(days=1),
        )

        response = self.client.get(self.url, {"period": "today"})

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "guest/leaderboard.html")
        self.assertEqual(response.context["period"], "today")
        self.assertEqual(
            list(response.context["leaderboard"]),
            [today_entry],
        )
        self.assertNotIn(yesterday_entry, response.context["leaderboard"])

    def test_week_period_shows_entries_from_last_seven_days(self):
        recent_entry = self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now() - timedelta(days=6),
        )
        old_entry = self.create_leaderboard_entry(
            score=200,
            finished_at=timezone.now() - timedelta(days=8),
        )

        response = self.client.get(self.url, {"period": "week"})

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "guest/leaderboard.html")
        self.assertEqual(response.context["period"], "week")
        self.assertEqual(
            list(response.context["leaderboard"]),
            [recent_entry],
        )
        self.assertNotIn(old_entry, response.context["leaderboard"])

    def test_week_period_boundary_exactly_seven_days_ago_is_included(self):
        # view uses finished_at__gte=week_ago, so an entry created "now" and
        # compared a few microseconds later should still be >= week_ago.
        boundary_entry = self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now() - timedelta(days=7) + timedelta(minutes=1),
        )

        response = self.client.get(self.url, {"period": "week"})

        self.assertIn(boundary_entry, response.context["leaderboard"])

    def test_unrecognized_period_falls_back_to_all_entries(self):
        entry = self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now() - timedelta(days=100),
        )

        response = self.client.get(self.url, {"period": "bogus"})

        self.assertEqual(response.context["period"], "bogus")
        self.assertEqual(list(response.context["leaderboard"]), [entry])

    # --- Difficulty filtering ---

    def test_only_matching_difficulty_entries_are_shown_by_default(self):
        normal_entry = self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now(),
            difficulty="normal",
        )
        hard_entry = self.create_leaderboard_entry(
            score=200,
            finished_at=timezone.now(),
            difficulty="hard",
        )

        response = self.client.get(self.url)

        self.assertEqual(list(response.context["leaderboard"]), [normal_entry])
        self.assertNotIn(hard_entry, response.context["leaderboard"])

    def test_explicit_difficulty_filters_correctly(self):
        normal_entry = self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now(),
            difficulty="normal",
        )
        hard_entry = self.create_leaderboard_entry(
            score=200,
            finished_at=timezone.now(),
            difficulty="hard",
        )

        response = self.client.get(self.url, {"difficulty": "hard"})

        self.assertEqual(response.context["difficulty"], "hard")
        self.assertEqual(list(response.context["leaderboard"]), [hard_entry])
        self.assertNotIn(normal_entry, response.context["leaderboard"])

    def test_difficulty_filter_is_case_insensitive(self):
        hard_entry = self.create_leaderboard_entry(
            score=200,
            finished_at=timezone.now(),
            difficulty="hard",
        )

        response = self.client.get(self.url, {"difficulty": "HARD"})

        # context reflects the raw querystring value, not the lowercased one
        self.assertEqual(response.context["difficulty"], "HARD")
        self.assertEqual(list(response.context["leaderboard"]), [hard_entry])

    def test_unknown_difficulty_returns_empty_leaderboard(self):
        self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now(),
            difficulty="normal",
        )

        response = self.client.get(self.url, {"difficulty": "impossible"})

        self.assertEqual(list(response.context["leaderboard"]), [])

    # --- Combined filters ---

    def test_period_and_difficulty_filters_combine(self):
        matching_entry = self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now(),
            difficulty="hard",
        )
        wrong_difficulty = self.create_leaderboard_entry(
            score=200,
            finished_at=timezone.now(),
            difficulty="normal",
        )
        wrong_period = self.create_leaderboard_entry(
            score=300,
            finished_at=timezone.now() - timedelta(days=10),
            difficulty="hard",
        )

        response = self.client.get(
            self.url, {"period": "week", "difficulty": "hard"}
        )

        self.assertEqual(
            list(response.context["leaderboard"]),
            [matching_entry],
        )
        self.assertNotIn(wrong_difficulty, response.context["leaderboard"])
        self.assertNotIn(wrong_period, response.context["leaderboard"])

    # --- Ordering ---

    def test_leaderboard_is_sorted_by_score_descending(self):
        low_score = self.create_leaderboard_entry(
            score=10,
            finished_at=timezone.now(),
        )
        high_score = self.create_leaderboard_entry(
            score=100,
            finished_at=timezone.now(),
        )
        medium_score = self.create_leaderboard_entry(
            score=50,
            finished_at=timezone.now(),
        )

        response = self.client.get(self.url)

        self.assertEqual(
            list(response.context["leaderboard"]),
            [high_score, medium_score, low_score],
        )

    # --- Empty state ---

    def test_no_entries_returns_empty_leaderboard(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["leaderboard"]), [])


class ShowGuestStickersTests(TestCase):
    def setUp(self):
        self.url = reverse("guest_stickers")

        # Add any mandatory Collection fields here.
        self.collection = Collection.objects.create(
            name="Test Collection", active=1
        )

    def create_sticker(self, rarity, number, collection=None):
        return Sticker.objects.create(
            name=f"{rarity.title()} Sticker {number}",
            rarity=rarity,
            src=f"stickers/{rarity}_{number}.png",
            collection=collection or self.collection,
        )

    def test_anonymous_user_sees_stickers_page(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "guest/stickers.html")

    def test_stickers_are_grouped_by_rarity(self):
        common_1 = self.create_sticker("common", 1)
        common_2 = self.create_sticker("common", 2)
        rare = self.create_sticker("rare", 1)
        epic = self.create_sticker("epic", 1)

        response = self.client.get(self.url)

        self.assertEqual(
            list(response.context["common_stickers"]),
            [common_1, common_2],
        )
        self.assertEqual(
            list(response.context["rare_stickers"]),
            [rare],
        )
        self.assertEqual(
            list(response.context["epic_stickers"]),
            [epic],
        )

    def test_regular_authenticated_user_redirects_to_dashboard(self):
        user = User.objects.create_user(
            username="regular_user",
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("dashboard"))

    def test_superuser_redirects_to_admin_users(self):
        superuser = User.objects.create_superuser(
            username="admin_user",
            email="admin@example.com",
            password="test-password",
        )
        self.client.force_login(superuser)

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("admin_users"))


