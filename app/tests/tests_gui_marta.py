"""
    Author: Marta Runtić

    Selenium GUI tests for functionality available to the guest.
"""

from datetime import datetime, timedelta, timezone as dt_timezone

from django.contrib.auth.models import User
from django.utils import timezone
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from app.models import Collection, Leaderboard, Sticker
from .base_gui_test import BaseTest


class GuestGuiBaseTest(BaseTest):
    """Shared URLs and helper methods for guest GUI tests."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.BASE_URL = cls.live_server_url
        cls.INDEX_URL = f"{cls.BASE_URL}/"

        cls.GUEST_DASHBOARD_URL = (
            f"{cls.BASE_URL}/guest/dashboard/"
        )
        cls.GUEST_STICKERS_URL = (
            f"{cls.BASE_URL}/guest/stickers/"
        )
        cls.GUEST_LEADERBOARD_URL = (
            f"{cls.BASE_URL}/guest/leaderboard/"
        )

    def setUp(self):
        super().setUp()
        self.wait = WebDriverWait(
            self.driver,
            10
        )


class GuestStickersTests(GuestGuiBaseTest):
    """Tests for displaying stickers to the guest."""

    def setUp(self):
        super().setUp()

        collection = Collection.objects.create(
            name="Planets",
            active=1
        )

        Sticker.objects.create(
            name="Earth",
            rarity="common",
            src="earth.png",
            collection=collection
        )

        Sticker.objects.create(
            name="Mars",
            rarity="rare",
            src="mars.png",
            collection=collection
        )

        Sticker.objects.create(
            name="Saturn",
            rarity="epic",
            src="saturn.png",
            collection=collection
        )

        self.driver.get(
            self.GUEST_STICKERS_URL
        )

        self.wait.until(
            EC.presence_of_element_located(
                (
                    By.CSS_SELECTOR,
                    ".sticker-cart"
                )
            )
        )

    # ==========================================================
    # Helper methods
    # ==========================================================

    def get_sticker_cards(self):
        return self.driver.find_elements(
            By.CSS_SELECTOR,
            ".sticker-cart"
        )

    def assert_stickers_of_rarity_are_displayed(
        self,
        rarity
    ):
        stickers = self.driver.find_elements(
            By.CSS_SELECTOR,
            f".sticker-cart.{rarity}"
        )

        self.assertGreater(
            len(stickers),
            0,
            f"No {rarity} sticker is displayed."
        )

        for sticker in stickers:
            self.assertTrue(
                sticker.is_displayed()
            )

    # ==========================================================
    # Tests
    # ==========================================================

    def test_common_stickers_are_displayed(self):
        self.assert_stickers_of_rarity_are_displayed(
            "common"
        )

    def test_rare_stickers_are_displayed(self):
        self.assert_stickers_of_rarity_are_displayed(
            "rare"
        )

    def test_epic_stickers_are_displayed(self):
        self.assert_stickers_of_rarity_are_displayed(
            "epic"
        )

    def test_sticker_name_is_displayed(self):
        sticker_cards = self.get_sticker_cards()

        self.assertGreater(
            len(sticker_cards),
            0,
            "There are no stickers on the page."
        )

        for card in sticker_cards:
            info = card.find_element(
                By.CLASS_NAME,
                "info"
            ).text

            name_lines = [
                line
                for line in info.splitlines()
                if line.startswith("Name:")
            ]

            self.assertEqual(
                len(name_lines),
                1,
                (
                    "The card does not display "
                    "exactly one Name field."
                )
            )

            sticker_name = (
                name_lines[0]
                .replace("Name:", "")
                .strip()
            )

            self.assertTrue(
                sticker_name,
                "The sticker name is empty."
            )

    def test_collection_name_is_displayed(self):
        sticker_cards = self.get_sticker_cards()

        self.assertGreater(
            len(sticker_cards),
            0,
            "There are no stickers on the page."
        )

        for card in sticker_cards:
            info = card.find_element(
                By.CLASS_NAME,
                "info"
            ).text

            collection_lines = [
                line
                for line in info.splitlines()
                if line.startswith("Collection:")
            ]

            self.assertEqual(
                len(collection_lines),
                1,
                (
                    "The card does not display "
                    "exactly one Collection field."
                )
            )

            collection_name = (
                collection_lines[0]
                .replace("Collection:", "")
                .strip()
            )

            self.assertTrue(
                collection_name,
                "The collection name is empty."
            )

    def test_guest_has_no_trade_controls(self):
        """
        A guest must not see the trade buttons
        or sticker selection.
        """
        self.assertEqual(
            len(
                self.driver.find_elements(
                    By.CSS_SELECTOR,
                    ".trade-btn"
                )
            ),
            0
        )

        self.assertEqual(
            len(
                self.driver.find_elements(
                    By.CSS_SELECTOR,
                    ".select-btn"
                )
            ),
            0
        )


class GuestLeaderboardTests(GuestGuiBaseTest):
    """Leaderboard tests for the guest."""

    def setUp(self):
        super().setUp()

        user2 = User.objects.create_user(
            "sofija",
            "sofija@gmail.com",
            "sofija123"
        )
        user3 = User.objects.create_user(
            "dusica",
            "dusica@gmail.com",
            "dusica123"
        )
        user4 = User.objects.create_user(
            "mihajlo",
            "mihajlo@gmail.com",
            "mihajlo123"
        )
        user5 = User.objects.create_user(
            "marta",
            "marta@gmail.com",
            "marta123"
        )

        user_map = {
            2: user2,
            3: user3,
            4: user4,
            5: user5,
        }

        now = timezone.now()

        data = [
            (1, 1500, now - timedelta(days=120), 2, "hard"),
            (2, 1400, now - timedelta(days=90), 3, "hard"),
            (3, 1300, now - timedelta(days=60), 4, "normal"),
            (4, 1200, now - timedelta(days=30), 5, "easy"),
            (5, 1260, now - timedelta(days=6), 4, "normal"),
            (6, 760, now - timedelta(days=5), 4, "easy"),
            (7, 1770, now - timedelta(days=4), 4, "normal"),
            (8, 1450, now - timedelta(days=3), 2, "easy"),
            (9, 2380, now - timedelta(days=2), 3, "easy"),
            (10, 4125, now - timedelta(days=1), 4, "normal"),
            (11, 5670, now - timedelta(hours=20), 5, "normal"),
            (12, 6895, now - timedelta(hours=15), 2, "hard"),
            (13, 7210, now - timedelta(hours=10), 3, "hard"),
            (14, 3540, now - timedelta(hours=8), 4, "easy"),
            (15, 8765, now - timedelta(hours=6), 5, "hard"),
            (16, 4935, now - timedelta(hours=4), 2, "normal"),
            (17, 9320, now - timedelta(hours=2), 3, "hard"),
            (18, 2785, now - timedelta(hours=1), 4, "easy"),
            (19, 8150, now - timedelta(minutes=45), 5, "normal"),
            (20, 9995, now - timedelta(minutes=30), 2, "hard"),
            (21, 6375, now - timedelta(minutes=20), 3, "normal"),
            (22, 1860, now - timedelta(minutes=15), 4, "easy"),
            (23, 7540, now - timedelta(minutes=10), 5, "hard"),
            (24, 5280, now - timedelta(minutes=8), 2, "normal"),
            (25, 3410, now - timedelta(minutes=6), 3, "easy"),
            (26, 9050, now - timedelta(minutes=4), 4, "hard"),
            (27, 6625, now - timedelta(minutes=2), 5, "normal"),
        ]

        entries = [
            Leaderboard(
                idleaderboard=row[0],
                score=row[1],
                finished_at=row[2],
                iduser=user_map[row[3]],
                difficulty=row[4],
            )
            for row in data
        ]

        Leaderboard.objects.bulk_create(
            entries
        )

        self.driver.get(
            self.GUEST_LEADERBOARD_URL
        )

        self.wait.until(
            EC.presence_of_element_located(
                (
                    By.CSS_SELECTOR,
                    "table tbody"
                )
            )
        )

    # ==========================================================
    # Helper methods
    # ==========================================================

    def get_leaderboard_rows(self):
        table_rows = self.driver.find_elements(
            By.CSS_SELECTOR,
            "table tbody tr"
        )

        rows = []

        for table_row in table_rows:
            cells = table_row.find_elements(
                By.TAG_NAME,
                "td"
            )

            if len(cells) != 4:
                continue

            rows.append({
                "rank": int(
                    cells[0].text.strip()
                ),
                "username": (
                    cells[1].text.strip()
                ),
                "date": (
                    cells[2].text.strip()
                ),
                "score": int(
                    cells[3].text.strip()
                ),
            })

        return rows

    def get_select_elements(self):
        selects = self.driver.find_elements(
            By.CSS_SELECTOR,
            ".top-bar select"
        )

        self.assertGreaterEqual(
            len(selects),
            2,
            (
                "Two filters were not found "
                "on the leaderboard page."
            )
        )

        return selects

    def get_difficulty_select(self):
        return Select(
            self.get_select_elements()[0]
        )

    def get_period_select(self):
        return Select(
            self.get_select_elements()[1]
        )

    def select_period(self, value):
        old_table = self.driver.find_element(
            By.CSS_SELECTOR,
            "table tbody"
        )

        self.get_period_select().select_by_value(
            value
        )

        self.wait.until(
            EC.url_contains(
                f"period={value}"
            )
        )

        self.wait.until(
            EC.staleness_of(
                old_table
            )
        )

        self.wait.until(
            EC.presence_of_element_located(
                (
                    By.CSS_SELECTOR,
                    "table tbody"
                )
            )
        )

    def select_difficulty(self, value):
        old_table = self.driver.find_element(
            By.CSS_SELECTOR,
            "table tbody"
        )

        self.get_difficulty_select().select_by_value(
            value
        )

        self.wait.until(
            EC.url_contains(
                f"difficulty={value}"
            )
        )

        self.wait.until(
            EC.staleness_of(
                old_table
            )
        )

        self.wait.until(
            EC.presence_of_element_located(
                (
                    By.CSS_SELECTOR,
                    "table tbody"
                )
            )
        )

    def assert_scores_are_descending(
        self,
        rows
    ):
        scores = [
            row["score"]
            for row in rows
        ]

        self.assertEqual(
            scores,
            sorted(
                scores,
                reverse=True
            ),
            (
                "Results are not sorted "
                "descending by score."
            )
        )

    # ==========================================================
    # Sorting
    # ==========================================================

    def test_results_are_sorted_by_score_descending(
        self
    ):
        rows = self.get_leaderboard_rows()

        self.assertGreater(
            len(rows),
            0,
            (
                "For the test, at least one result must exist "
                "in the database."
            )
        )

        self.assert_scores_are_descending(
            rows
        )

    # ==========================================================
    # Time period filters
    # ==========================================================

    def test_today_filter(self):
        initial_rows = (
            self.get_leaderboard_rows()
        )

        self.select_period(
            "today"
        )

        today_rows = (
            self.get_leaderboard_rows()
        )

        selected_value = (
            self.get_period_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "today"
        )

        today = (
            datetime.now(
                dt_timezone.utc
            )
            .date()
            .isoformat()
        )

        for row in today_rows:
            self.assertEqual(
                row["date"],
                today,
                (
                    "The Today filter displays "
                    "a result that is not from today."
                )
            )

        self.assertLessEqual(
            len(today_rows),
            len(initial_rows)
        )

        self.assert_scores_are_descending(
            today_rows
        )

    def test_week_filter(self):
        initial_rows = (
            self.get_leaderboard_rows()
        )

        self.select_period(
            "week"
        )

        week_rows = (
            self.get_leaderboard_rows()
        )

        selected_value = (
            self.get_period_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "week"
        )

        oldest_allowed_date = (
            datetime.now(
                dt_timezone.utc
            )
            - timedelta(days=7)
        ).date()

        for row in week_rows:
            result_date = datetime.strptime(
                row["date"],
                "%Y-%m-%d"
            ).date()

            self.assertGreaterEqual(
                result_date,
                oldest_allowed_date,
                (
                    "The Week filter displays "
                    "a result older than seven days."
                )
            )

        self.assertLessEqual(
            len(week_rows),
            len(initial_rows)
        )

        self.assert_scores_are_descending(
            week_rows
        )

    def test_all_time_filter(self):
        initial_rows = (
            self.get_leaderboard_rows()
        )

        self.select_period(
            "today"
        )
        self.select_period(
            "all"
        )

        all_time_rows = (
            self.get_leaderboard_rows()
        )

        selected_value = (
            self.get_period_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "all"
        )

        self.assertEqual(
            all_time_rows,
            initial_rows,
            (
                "All time did not return "
                "all the initial results."
            )
        )

        self.assert_scores_are_descending(
            all_time_rows
        )

    # ==========================================================
    # Difficulty filters
    # ==========================================================

    def test_easy_difficulty_filter(self):
        self.select_difficulty(
            "easy"
        )

        selected_value = (
            self.get_difficulty_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "easy"
        )

        self.assert_scores_are_descending(
            self.get_leaderboard_rows()
        )

    def test_normal_difficulty_filter(self):
        self.select_difficulty(
            "easy"
        )
        self.select_difficulty(
            "normal"
        )

        selected_value = (
            self.get_difficulty_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "normal"
        )

        self.assert_scores_are_descending(
            self.get_leaderboard_rows()
        )

    def test_hard_difficulty_filter(self):
        self.select_difficulty(
            "hard"
        )

        selected_value = (
            self.get_difficulty_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "hard"
        )

        self.assert_scores_are_descending(
            self.get_leaderboard_rows()
        )