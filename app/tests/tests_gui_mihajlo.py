"""
    Author: Mihajlo Sićović (2023/0029)

    Python GUI tests for some of the `user_views` controllers.
"""

import time

from django.contrib.auth.models import User
from django.utils.dateparse import parse_datetime
from pip._internal.index import collector
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait
from datetime import datetime, timedelta, timezone

from app.models import Leaderboard, Sticker, Collection, HasSticker
from .base_gui_test import BaseTest


class UserGuiBaseTest(BaseTest):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.BASE_URL = cls.live_server_url
        cls.INDEX_URL = f"{cls.BASE_URL}/"
        cls.DASHBOARD_URL = f"{cls.BASE_URL}/dashboard/"
        cls.STICKERS_URL = f"{cls.BASE_URL}/stickers/"
        cls.PROFILES_URL = f"{cls.BASE_URL}/profiles/"
        cls.LEADERBOARD_URL = f"{cls.BASE_URL}/leaderboard/"
        cls.TRADING_URL = f"{cls.BASE_URL}/trading/"
        cls.PROFILE_URL = f"{cls.BASE_URL}/profile/"
        cls.LOGOUT_URL = f"{cls.BASE_URL}/logout/"

    USERNAME = "mihajlo"
    EMAIL = "mihajlo@gmail.com"
    PASSWORD = "mihajlo123"

    def setUp(self):
        super().setUp()
        self.wait = WebDriverWait(self.driver, 10)
        User.objects.create_user(self.USERNAME, self.EMAIL, self.PASSWORD)
        self.login_user()

    def login_user(self):
        self.driver.get(self.INDEX_URL)

        self.driver.find_element(
            By.NAME,
            "username"
        ).send_keys(self.USERNAME)

        self.driver.find_element(
            By.NAME,
            "password"
        ).send_keys(self.PASSWORD)

        self.driver.find_element(
            By.ID,
            "loginBtn"
        ).click()

        self.wait.until(
            EC.url_contains("/dashboard/")
        )

        self.assertIn(
            "/dashboard/",
            self.driver.current_url
        )

class UserGameTests(UserGuiBaseTest):

    def setUp(self):
        super().setUp()

        self.driver.get(self.DASHBOARD_URL)

        self.canvas = self.wait.until(
            EC.presence_of_element_located(
                (By.ID, "title-canvas")
            )
        )

        # Wait for game.js to load.
        self.wait.until(
            lambda driver:
                driver.execute_script(
                    "return typeof updateGame === 'function';"
                )
        )

        # Sounds are not the subject of these tests and can slow down execution.
        self.driver.execute_script(
            """
            if (typeof soundEnabled !== 'undefined') {
                soundEnabled = false;
            }
            """
        )

    # ==========================================================
    # Helper methods
    # ==========================================================

    def get_game_state(self):
        """
        Reads the current game state directly from game.js variables.
        """
        return self.driver.execute_script(
            """
            return {
                phase: phase,
                selectedItem: selectedItem,
                difficultyIndex: diffIndex,
                difficulty: DIFFICULTIES[diffIndex],

                playerX: player ? player.x : null,
                playerY: player ? player.y : null,

                bulletCount: playerBullets
                    ? playerBullets.length
                    : 0,

                score: typeof score === 'number'
                    ? score
                    : null,

                lives: typeof lives === 'number'
                    ? lives
                    : null,

                gameOver: gameOver,
                gameWon: gameWon,
                finalScore: finalScore,

                awardedSticker: awardedSticker
            };
            """
        )

    def press_key(self, code, key=None):
        """
        Dispatches keydown and keyup events to the document.
        """
        if key is None:
            key = code

        self.driver.execute_script(
            """
            const code = arguments[0];
            const key = arguments[1];

            document.dispatchEvent(
                new KeyboardEvent(
                    'keydown',
                    {
                        code: code,
                        key: key,
                        bubbles: true,
                        cancelable: true
                    }
                )
            );

            document.dispatchEvent(
                new KeyboardEvent(
                    'keyup',
                    {
                        code: code,
                        key: key,
                        bubbles: true,
                        cancelable: true
                    }
                )
            );
            """,
            code,
            key
        )

    def start_game(self):
        """
        Starts the game from the title screen.
        """
        self.driver.execute_script(
            """
            phase = 'title';
            selectedItem = 0;
            """
        )

        self.press_key(
            "Space",
            " "
        )

        self.wait.until(
            lambda driver:
                driver.execute_script(
                    "return phase;"
                ) == "game"
        )

    def update_game_with_key(self, key_code, seconds=0.15):
        """
        Simulates holding down a key during a single controlled
        call to updateGame().
        """
        self.driver.execute_script(
            """
            const keyCode = arguments[0];
            const duration = arguments[1];

            keys[keyCode] = true;
            updateGame(duration);
            keys[keyCode] = false;
            """,
            key_code,
            seconds
        )

    def submit_test_score(
        self,
        score_value,
        difficulty="EASY",
        won=False
    ):
        """
        Submits the score via the same submitScore function used by the game.
        """
        self.driver.execute_script(
            """
            scoreSubmitted = false;
            awardedSticker = null;

            submitScore(
                arguments[0],
                arguments[1],
                arguments[2]
            );
            """,
            score_value,
            difficulty,
            won
        )

        self.wait.until(
            lambda driver:
                driver.execute_script(
                    "return phase;"
                ) == "sticker"
        )

    # ==========================================================
    # Starting the game and difficulty
    # ==========================================================

    def test_game_starts(self):
        initial_state = self.get_game_state()

        self.assertEqual(
            initial_state["phase"],
            "title"
        )

        self.start_game()

        state = self.get_game_state()

        self.assertEqual(
            state["phase"],
            "game"
        )

        self.assertIsNotNone(
            state["playerX"]
        )

        self.assertIsNotNone(
            state["playerY"]
        )

        self.assertEqual(
            state["score"],
            0
        )

    def test_difficulty_can_be_selected(self):
        initial_state = self.get_game_state()

        self.assertEqual(
            initial_state["difficulty"],
            "EASY"
        )

        # Move from START GAME to DIFFICULTY.
        self.press_key(
            "ArrowDown",
            "ArrowDown"
        )

        state = self.get_game_state()

        self.assertEqual(
            state["selectedItem"],
            1
        )

        # Space changes EASY -> NORMAL.
        self.press_key(
            "Space",
            " "
        )

        state = self.get_game_state()

        self.assertEqual(
            state["difficulty"],
            "NORMAL"
        )

        self.assertEqual(
            state["difficultyIndex"],
            1
        )

    # ==========================================================
    # Shooting
    # ==========================================================

    def test_shooting_creates_bullet(self):
        self.start_game()

        before = self.get_game_state()

        self.driver.execute_script(
            """
            player.shootCooldown = 0;

            keys['Space'] = true;
            updateGame(0.01);
            keys['Space'] = false;
            """
        )

        after = self.get_game_state()

        self.assertGreater(
            after["bulletCount"],
            before["bulletCount"],
            "Shooting did not create a new bullet."
        )

    # ==========================================================
    # Player movement
    # ==========================================================

    def test_player_moves_up(self):
        self.start_game()

        self.driver.execute_script(
            """
            player.y = canvas.height - 100;
            """
        )

        before_y = self.get_game_state()["playerY"]

        self.update_game_with_key(
            "ArrowUp"
        )

        after_y = self.get_game_state()["playerY"]

        self.assertLess(
            after_y,
            before_y,
            "The player did not move up."
        )

    def test_player_moves_down(self):
        self.start_game()

        self.driver.execute_script(
            """
            player.y = canvas.height / 2 + 30;
            """
        )

        before_y = self.get_game_state()["playerY"]

        self.update_game_with_key(
            "ArrowDown"
        )

        after_y = self.get_game_state()["playerY"]

        self.assertGreater(
            after_y,
            before_y,
            "The player did not move down."
        )

    def test_player_moves_left(self):
        self.start_game()

        self.driver.execute_script(
            """
            player.x = canvas.width / 2;
            """
        )

        before_x = self.get_game_state()["playerX"]

        self.update_game_with_key(
            "ArrowLeft"
        )

        after_x = self.get_game_state()["playerX"]

        self.assertLess(
            after_x,
            before_x,
            "The player did not move left."
        )

    def test_player_moves_right(self):
        self.start_game()

        self.driver.execute_script(
            """
            player.x = canvas.width / 2;
            """
        )

        before_x = self.get_game_state()["playerX"]

        self.update_game_with_key(
            "ArrowRight"
        )

        after_x = self.get_game_state()["playerX"]

        self.assertGreater(
            after_x,
            before_x,
            "The player did not move right."
        )

    # ==========================================================
    # Score and lives
    # ==========================================================

    def test_score_increases_after_hit(self):
        self.start_game()

        before_score = self.get_game_state()["score"]

        self.driver.execute_script(
            """
            alienShootTimer = 999;

            const alien = aliens.find(
                item => item.alive
            );

            if (!alien) {
                throw new Error(
                    'No alive alien available for test.'
                );
            }

            /*
             * We place the bullet directly inside the alien,
             * so updateGame processes the actual collision logic.
             */
            playerBullets = [{
                x: alien.x + alien.w / 2,
                y: alien.y + alien.h / 2
            }];

            updateGame(0.001);
            """
        )

        after_score = self.get_game_state()["score"]

        self.assertGreater(
            after_score,
            before_score,
            "The score did not increase after the hit."
        )

    def test_life_decreases(self):
        self.start_game()

        before_lives = self.get_game_state()["lives"]

        self.driver.execute_script(
            """
            alienShootTimer = 999;

            alienBullets = [{
                x: player.x + player.w / 2,
                y: player.y + player.h / 2
            }];

            updateGame(0.001);
            """
        )

        after_lives = self.get_game_state()["lives"]

        self.assertEqual(
            after_lives,
            before_lives - 1,
            "The number of lives did not decrease after the hit."
        )

    # ==========================================================
    # End of the game
    # ==========================================================

    def test_game_ends(self):
        self.start_game()

        self.driver.execute_script(
            """
            lives = 1;
            score = 250;
            alienShootTimer = 999;

            alienBullets = [{
                x: player.x + player.w / 2,
                y: player.y + player.h / 2
            }];

            updateGame(0.001);
            """
        )

        state = self.get_game_state()

        self.assertTrue(
            state["gameOver"],
            "The game did not end when the user lost their last life."
        )

        self.assertEqual(
            state["lives"],
            0
        )

        self.assertEqual(
            state["finalScore"],
            250
        )

    # ==========================================================
    # Backend — score and sticker
    # ==========================================================

    def test_result_is_saved_to_leaderboard(self):
        """
        Submits a unique score via the real /api/game-over/
        endpoint and then looks for it on the leaderboard page.
        """
        unique_score = (
            700000
            + int(time.time()) % 100000
        )

        self.submit_test_score(
            score_value=unique_score,
            difficulty="EASY",
            won=True
        )

        self.driver.get(
            f"{self.LEADERBOARD_URL}"
            "?difficulty=easy&period=all"
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "table tbody")
            )
        )

        score_cells = self.driver.find_elements(
            By.CSS_SELECTOR,
            "table tbody tr td:last-child"
        )

        displayed_scores = [
            cell.text.strip()
            for cell in score_cells
        ]

        self.assertIn(
            str(unique_score),
            displayed_scores,
            "The game score is not displayed in the leaderboard table."
        )

    def test_user_receives_sticker(self):
        """
        Simulates a finished winning game with a high score
        and checks the response of the game-over endpoint.
        """
        collection = Collection.objects.create(name='Planets', active=1)

        Sticker.objects.create(
            rarity='epic',
            name='Saturn',
            collection=collection,
            src='saturn.png'
        )

        unique_score = (
            900000
            + int(time.time()) % 100000
        )

        self.submit_test_score(
            score_value=unique_score,
            difficulty="HARD",
            won=True
        )

        state = self.get_game_state()

        sticker = state["awardedSticker"]

        self.assertIsNotNone(
            sticker,
            "The winning game did not award a sticker to the user."
        )

        self.assertTrue(
            sticker.get("name"),
            "The awarded sticker has no name."
        )

        self.assertTrue(
            sticker.get("rarity"),
            "The awarded sticker has no rarity."
        )

        self.assertTrue(
            sticker.get("collection"),
            "The awarded sticker has no collection."
        )

class UserProfilesTests(UserGuiBaseTest):

    def setUp(self):
        super().setUp()

        User.objects.create_user("sofija", "sofija@gmail.com", "sofija123")
        User.objects.create_user("dusica", "dusica@gmail.com", "dusica123")
        User.objects.create_user("marta", "marta@gmail.com", "marta123")

        self.driver.get(
            self.PROFILES_URL
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.ID, "searchBtn")
            )
        )

    # ---------------------------------------------------------
    # Helper methods
    # ---------------------------------------------------------

    def search_user(self, username):
        search = self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".searchBar input[type='text']")
            )
        )

        search.send_keys(username)

        self.wait.until(
            lambda driver:
            search.get_attribute("value") == username
        )

        self.assertEqual(
            username,
            search.get_attribute("value"),
            "Username was not written into the search field."
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.ID, "searchBtn")
            )
        ).click()

        self.wait.until(
            lambda driver:
            len(driver.find_elements(By.CLASS_NAME, "userRow")) > 0
            or driver.find_element(
                By.ID, "empty"
            ).value_of_css_property("display") != "none"
        )
    # ---------------------------------------------------------
    # Tests
    # ---------------------------------------------------------

    def test_profiles_page_opens(self):
        """
        Checks that the page opens successfully
        and that a search field exists.
        """

        self.assertIn(
            "/profiles/",
            self.driver.current_url
        )

        self.assertTrue(
            self.driver.find_element(
                By.ID,
                "searchBtn"
            ).is_displayed()
        )

        self.assertTrue(
            self.driver.find_element(
                By.CSS_SELECTOR,
                "input[type='text']"
            ).is_displayed()
        )

    def test_user_search(self):
        """
        After a successful search, at least one
        result appears.
        """

        self.search_user("du")

        self.wait.until(
            EC.presence_of_element_located(
                (By.CLASS_NAME, "userRow")
            )
        )

        results = self.driver.find_elements(
            By.CLASS_NAME,
            "userRow"
        )

        self.assertGreater(
            len(results),
            0
        )

    def test_existing_user_is_displayed(self):
        """
        Searching for an existing user displays
        their username.
        """


        existing_user = "marta"

        self.search_user(existing_user)

        self.wait.until(
            EC.presence_of_element_located(
                (By.CLASS_NAME, "userRow")
            )
        )

        usernames = [
            row.text.strip()
            for row in self.driver.find_elements(
                By.CLASS_NAME,
                "userRow"
            )
        ]

        self.assertIn(
            existing_user,
            usernames
        )

    def test_non_existing_user_shows_no_results(self):
        self.search_user(
            "selenium_user_that_does_not_exist_12345"
        )

        empty = self.driver.find_element(
            By.ID,
            "empty"
        )

        self.assertTrue(
            empty.is_displayed()
        )

        self.assertEqual(
            empty.text.strip(),
            "No users found"
        )

    def test_profile_can_be_opened_for_viewing(self):
        """
        Clicking a search result opens
        the user's profile.
        """

        existing_user = "marta"

        self.search_user(existing_user)

        self.wait.until(
            EC.presence_of_element_located(
                (By.CLASS_NAME, "userRow")
            )
        )

        row = self.driver.find_element(
            By.CLASS_NAME,
            "userRow"
        )

        row.click()

        self.wait.until(
            EC.url_contains("/profile/")
        )

        heading = self.driver.find_element(
            By.TAG_NAME,
            "h2"
        )

        self.assertIn(
            existing_user,
            heading.text
        )

        self.assertIn(
            "Sticker collection",
            heading.text
        )

class UserLeaderboardTests(UserGuiBaseTest):

    def setUp(self):
        super().setUp()

        user2 = User.objects.create_user("sofija", "sofija@gmail.com", "sofija123")
        user3 = User.objects.create_user("dusica", "dusica@gmail.com", "dusica123")
        user5 = User.objects.create_user("marta", "marta@gmail.com", "marta123")
        user4 = User.objects.get(username="mihajlo")

        user_map = {
            2: user2,
            3: user3,
            4: user4,
            5: user5,
        }

        data = [
            (1, 1500, '2026-01-25 02:17:30.784672', 2, 'hard'),
            (2, 1400, '2026-02-12 22:56:30.785599', 3, 'hard'),
            (3, 1300, '2026-05-20 20:57:30.785924', 4, 'normal'),
            (4, 1200, '2026-03-18 13:27:30.786266', 5, 'easy'),
            (5, 1260, '2026-07-10 17:27:10.855653', 4, 'normal'),
            (6, 760, '2026-07-10 17:29:27.236236', 4, 'easy'),
            (7, 1770, '2026-07-10 18:01:44.235666', 4, 'normal'),
            (8, 1450, '2026-07-01 10:15:22.000000', 2, 'easy'),
            (9, 2380, '2026-07-01 14:32:10.000000', 3, 'easy'),
            (10, 4125, '2026-07-02 09:05:47.000000', 4, 'normal'),
            (11, 5670, '2026-07-02 18:41:33.000000', 5, 'normal'),
            (12, 6895, '2026-07-03 11:28:15.000000', 2, 'hard'),
            (13, 7210, '2026-07-03 20:54:08.000000', 3, 'hard'),
            (14, 3540, '2026-07-04 08:12:51.000000', 4, 'easy'),
            (15, 8765, '2026-07-04 16:39:20.000000', 5, 'hard'),
            (16, 4935, '2026-07-05 13:47:05.000000', 2, 'normal'),
            (17, 9320, '2026-07-05 21:10:44.000000', 3, 'hard'),
            (18, 2785, '2026-07-06 10:03:18.000000', 4, 'easy'),
            (19, 8150, '2026-07-06 19:26:37.000000', 5, 'normal'),
            (20, 9995, '2026-07-07 15:44:12.000000', 2, 'hard'),
            (21, 6375, '2026-07-08 12:17:56.000000', 3, 'normal'),
            (22, 1860, '2026-07-09 09:31:40.000000', 4, 'easy'),
            (23, 7540, '2026-07-09 22:08:13.000000', 5, 'hard'),
            (24, 5280, '2026-07-10 11:55:29.000000', 2, 'normal'),
            (25, 3410, '2026-07-10 17:42:01.000000', 3, 'easy'),
            (26, 9050, '2026-07-11 08:14:45.000000', 4, 'hard'),
            (27, 6625, '2026-07-11 13:50:30.000000', 5, 'normal'),
        ]

        entries = [
            Leaderboard(
                idleaderboard=row[0],
                score=row[1],
                finished_at=parse_datetime(row[2]),
                iduser=user_map[row[3]],
                difficulty=row[4],
            )
            for row in data
        ]

        Leaderboard.objects.bulk_create(entries)

        self.driver.get(self.LEADERBOARD_URL)

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "table tbody")
            )
        )

    # ==========================================================
    # Helper methods
    # ==========================================================

    def get_leaderboard_rows(self):
        """
        Reads all valid rows of the leaderboard table.

        Returns a list of the form:
        [
            {
                "rank": 1,
                "username": "sofija",
                "date": "2026-07-12",
                "score": 500
            }
        ]

        If only the 'No leaderboard data.' message is present,
        returns an empty list.
        """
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

            # A row with the empty-table message does not have four columns.
            if len(cells) != 4:
                continue

            rows.append({
                "rank": int(cells[0].text.strip()),
                "username": cells[1].text.strip(),
                "date": cells[2].text.strip(),
                "score": int(cells[3].text.strip()),
            })

        return rows

    def get_select_elements(self):
        """
        On the leaderboard page we expect two select elements:

        1. difficulty
        2. period
        """
        selects = self.driver.find_elements(
            By.CSS_SELECTOR,
            ".top-bar select"
        )

        self.assertGreaterEqual(
            len(selects),
            2,
            "Two filters were not found on the leaderboard page."
        )

        return selects

    def get_difficulty_select(self):
        """
        The first select represents the game difficulty.
        """
        return Select(
            self.get_select_elements()[0]
        )

    def get_period_select(self):
        """
        The second select represents the time period.
        """
        return Select(
            self.get_select_elements()[1]
        )

    def select_period(self, value):
        """
        Selects the time period and waits for the table to reload.
        """
        old_table = self.driver.find_element(
            By.CSS_SELECTOR,
            "table tbody"
        )

        self.get_period_select().select_by_value(
            value
        )

        self.wait.until(
            EC.url_contains(f"period={value}")
        )

        self.wait.until(
            EC.staleness_of(old_table)
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "table tbody")
            )
        )

    def select_difficulty(self, value):
        """
        Selects the game difficulty and waits for the table to reload.
        """
        old_table = self.driver.find_element(
            By.CSS_SELECTOR,
            "table tbody"
        )

        self.get_difficulty_select().select_by_value(
            value
        )

        self.wait.until(
            EC.url_contains(f"difficulty={value}")
        )

        self.wait.until(
            EC.staleness_of(old_table)
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "table tbody")
            )
        )

    def assert_scores_are_descending(self, rows):
        scores = [
            row["score"]
            for row in rows
        ]

        self.assertEqual(
            scores,
            sorted(scores, reverse=True),
            "Results are not sorted descending by score."
        )

    # ==========================================================
    # Sorting
    # ==========================================================

    def test_results_are_sorted_by_score_descending(self):
        rows = self.get_leaderboard_rows()

        self.assertGreater(
            len(rows),
            0,
            "For the test, at least one result must exist in the database."
        )

        self.assert_scores_are_descending(
            rows
        )

    # ==========================================================
    # Time period filters
    # ==========================================================

    def test_today_filter(self):
        initial_rows = self.get_leaderboard_rows()

        self.select_period("today")

        today_rows = self.get_leaderboard_rows()

        selected_value = (
            self.get_period_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "today"
        )

        today = datetime.now(
            timezone.utc
        ).date().isoformat()

        for row in today_rows:
            self.assertEqual(
                row["date"],
                today,
                "The Today filter displays a result that is not from today."
            )

        self.assertLessEqual(
            len(today_rows),
            len(initial_rows)
        )

        self.assert_scores_are_descending(
            today_rows
        )

    def test_week_filter(self):
        initial_rows = self.get_leaderboard_rows()

        self.select_period("week")

        week_rows = self.get_leaderboard_rows()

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
            datetime.now(timezone.utc)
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
                "The Week filter displays a result older than seven days."
            )

        self.assertLessEqual(
            len(week_rows),
            len(initial_rows)
        )

        self.assert_scores_are_descending(
            week_rows
        )

    def test_all_time_filter(self):
        initial_rows = self.get_leaderboard_rows()

        # First we change the period so we can check returning to All time.
        self.select_period("today")
        self.select_period("all")

        all_time_rows = self.get_leaderboard_rows()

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
            "All time did not return all the initial results."
        )

        self.assert_scores_are_descending(
            all_time_rows
        )

    # ==========================================================
    # Difficulty filters
    # ==========================================================

    def test_easy_difficulty_filter(self):
        self.select_difficulty("easy")

        selected_value = (
            self.get_difficulty_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "easy"
        )

        rows = self.get_leaderboard_rows()

        self.assert_scores_are_descending(
            rows
        )

    def test_normal_difficulty_filter(self):
        """
        In the interface, the second difficulty is called Normal.

        If your HTML uses value='medium', replace 'normal'
        with 'medium' in this method.
        """
        self.select_difficulty("easy")
        self.select_difficulty("normal")

        selected_value = (
            self.get_difficulty_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "normal"
        )

        rows = self.get_leaderboard_rows()

        self.assert_scores_are_descending(
            rows
        )

    def test_hard_difficulty_filter(self):
        self.select_difficulty("hard")

        selected_value = (
            self.get_difficulty_select()
            .first_selected_option
            .get_attribute("value")
        )

        self.assertEqual(
            selected_value,
            "hard"
        )

        rows = self.get_leaderboard_rows()

        self.assert_scores_are_descending(
            rows
        )


class UserTradingTests(UserGuiBaseTest):

    # Trade sender — the same user as in UserGuiBaseTest.
    SENDER_USERNAME = UserGuiBaseTest.USERNAME
    SENDER_PASSWORD = UserGuiBaseTest.PASSWORD

    # Adjust to match the actual data of another regular user.
    RECEIVER_USERNAME = "marta"
    RECEIVER_EMAIL = "marta@gmail.com"
    RECEIVER_PASSWORD = "marta123"

    def setUp(self):
        super().setUp()

        user5 = User.objects.create_user(self.RECEIVER_USERNAME, self.RECEIVER_EMAIL, self.RECEIVER_PASSWORD)
        user4 = User.objects.get(username=self.SENDER_USERNAME)

        collection = Collection.objects.create(name='Planets', active=1)

        sticker1 = Sticker.objects.create(name='Earth', rarity='common', src='earth.png', collection=collection)
        sticker2 = Sticker.objects.create(name='Mars', rarity='rare', src='mars.png', collection=collection)
        sticker3 = Sticker.objects.create(name='Jupiter', rarity='rare', src='jupiter.png', collection=collection)
        sticker4 = Sticker.objects.create(name='Uranus', rarity='rare', src='uranus.png', collection=collection)
        sticker7 = Sticker.objects.create(name='Saturn', rarity='epic', src='saturn.png', collection=collection)
        sticker8 = Sticker.objects.create(name='Neptune', rarity='epic', src='neptune.png', collection=collection)

        HasSticker.objects.create(iduser_id=user4.id, idsticker_id=sticker1.idsticker, quantity=6)
        HasSticker.objects.create(iduser_id=user4.id, idsticker_id=sticker8.idsticker, quantity=1)
        HasSticker.objects.create(iduser_id=user4.id, idsticker_id=sticker7.idsticker, quantity=1)
        HasSticker.objects.create(iduser_id=user5.id, idsticker_id=sticker2.idsticker, quantity=2)
        HasSticker.objects.create(iduser_id=user5.id, idsticker_id=sticker3.idsticker, quantity=1)
        HasSticker.objects.create(iduser_id=user5.id, idsticker_id=sticker4.idsticker, quantity=4)

        # UserGuiBaseTest has already logged in the sender, e.g. the user sofija.
        self.wait.until(
            EC.url_contains("/dashboard/")
        )

    # ==========================================================
    # Helper methods
    # ==========================================================

    def logout_current_user(self):
        """
        Logs out the currently logged-in user.
        """
        self.driver.get(self.LOGOUT_URL)

        self.wait.until(
            EC.url_contains("/")
        )

    def login_as(self, username, password):
        """
        Logs in the given user.
        """
        self.driver.get(self.INDEX_URL)

        self.driver.find_element(
            By.NAME,
            "username"
        ).send_keys(username)

        self.driver.find_element(
            By.NAME,
            "password"
        ).send_keys(password)

        self.driver.find_element(
            By.ID,
            "loginBtn"
        ).click()

        self.wait.until(
            EC.url_contains("/dashboard/")
        )

    def switch_to_receiver(self):
        """
        Logs out the sender and logs in the trade receiver.
        """
        self.logout_current_user()

        self.login_as(
            self.RECEIVER_USERNAME,
            self.RECEIVER_PASSWORD
        )

    def search_for_user(self, username):
        """
        Opens the Profiles page, searches for a user and waits for the result.
        """
        self.driver.get(self.PROFILES_URL)

        search_input = self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".searchBar input[type='text']")
            )
        )

        search_input.send_keys(username)

        self.assertEqual(
            search_input.get_attribute("value"),
            username
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.ID, "searchBtn")
            )
        ).click()

        self.wait.until(
            lambda driver:
                len(driver.find_elements(
                    By.CLASS_NAME,
                    "userRow"
                )) > 0
                or driver.find_element(
                    By.ID,
                    "empty"
                ).value_of_css_property("display") != "none"
        )

    def open_user_profile(self, username):
        """
        Searches for a user and opens their profile.
        """
        self.search_for_user(username)

        matching_rows = self.driver.find_elements(
            By.XPATH,
            (
                "//div[contains(@class, 'userRow') "
                f"and normalize-space()='{username}']"
            )
        )

        self.assertGreater(
            len(matching_rows),
            0,
            f'User "{username}" was not found in the results.'
        )

        row = matching_rows[0]

        row.click()

        self.wait.until(
            EC.url_contains(
                f"/profile/?user={username}"
            )
        )

        heading = self.wait.until(
            EC.visibility_of_element_located(
                (By.CSS_SELECTOR, ".main > h2")
            )
        )

        self.assertIn(
            username,
            heading.text
        )

    def choose_first_target_sticker(self):
        """
        On the receiver's profile, picks the first sticker that has a Trade button.

        Returns the name of the chosen other user's sticker.
        """
        trade_buttons = self.driver.find_elements(
            By.CSS_SELECTOR,
            ".sticker-cart .trade-btn"
        )

        if not trade_buttons:
            self.skipTest(
                f'User "{self.RECEIVER_USERNAME}" has no sticker '
                "that can be chosen for trading."
            )

        trade_button = trade_buttons[0]

        target_card = trade_button.find_element(
            By.XPATH,
            "./ancestor::div[contains(@class, 'sticker-cart')][1]"
        )

        info_text = target_card.find_element(
            By.CLASS_NAME,
            "info"
        ).text

        target_sticker_name = None

        for line in info_text.splitlines():
            if line.startswith("Name:"):
                target_sticker_name = (
                    line.replace("Name:", "").strip()
                )
                break

        self.assertTrue(
            target_sticker_name,
            "Unable to read the name of the other user's sticker."
        )

        trade_button.click()

        self.wait.until(
            EC.url_contains("/trade/new/")
        )

        chosen_heading = self.wait.until(
            EC.visibility_of_element_located(
                (By.CSS_SELECTOR, ".chosen h3")
            )
        )

        self.assertIn(
            self.RECEIVER_USERNAME,
            chosen_heading.text
        )

        chosen_sticker_info = self.driver.find_element(
            By.CSS_SELECTOR,
            ".chosen .sticker-cart"
        ).text

        self.assertIn(
            target_sticker_name,
            chosen_sticker_info
        )

        return target_sticker_name

    def get_own_sticker_select_buttons(self):
        """
        Returns the Select buttons for the stickers the sender owns.
        """
        return self.driver.find_elements(
            By.CSS_SELECTOR,
            ".sticker-collection .select-btn"
        )

    def select_first_own_sticker_and_send_offer(self):
        """
        Selects the first available own sticker.

        Clicking Select immediately sends the offer through the create_trade view.
        """
        select_buttons = self.get_own_sticker_select_buttons()

        if not select_buttons:
            self.skipTest(
                f'User "{self.SENDER_USERNAME}" has no suitable '
                "sticker to offer."
            )

        select_button = select_buttons[0]

        own_card = select_button.find_element(
            By.XPATH,
            "./ancestor::div[contains(@class, 'sticker-cart')][1]"
        )

        own_info = own_card.find_element(
            By.CLASS_NAME,
            "info"
        ).text

        own_sticker_name = None

        for line in own_info.splitlines():
            if line.startswith("Name:"):
                own_sticker_name = (
                    line.replace("Name:", "").strip()
                )
                break

        form = select_button.find_element(
            By.XPATH,
            "./ancestor::form[1]"
        )

        my_sticker_id = form.find_element(
            By.CSS_SELECTOR,
            "input[name='my_sticker_id']"
        ).get_attribute("value")

        target_user_id = form.find_element(
            By.CSS_SELECTOR,
            "input[name='target_user_id']"
        ).get_attribute("value")

        target_sticker_id = form.find_element(
            By.CSS_SELECTOR,
            "input[name='target_sticker_id']"
        ).get_attribute("value")

        self.assertTrue(my_sticker_id)
        self.assertTrue(target_user_id)
        self.assertTrue(target_sticker_id)

        select_button.click()

        self.wait.until(
            EC.url_contains("/profiles/")
        )

        return own_sticker_name

    def create_trade_offer_through_gui(self):
        """
        Runs the full flow of sending an offer:
        Profiles → receiver's profile → their sticker → own sticker.
        """
        self.open_user_profile(
            self.RECEIVER_USERNAME
        )

        target_sticker = self.choose_first_target_sticker()

        own_sticker = (
            self.select_first_own_sticker_and_send_offer()
        )

        return {
            "target_sticker": target_sticker,
            "own_sticker": own_sticker,
        }

    def open_trading_page(self):
        self.driver.get(self.TRADING_URL)

        self.wait.until(
            EC.presence_of_element_located(
                (By.ID, "incoming-trades")
            )
        )

    def find_incoming_trade_from(self, sender_username):
        """
        Finds the trade card of a specific sender.
        """
        cards = self.driver.find_elements(
            By.CSS_SELECTOR,
            ".trade-card"
        )

        for card in cards:
            header = card.find_element(
                By.CLASS_NAME,
                "trade-header"
            ).text

            if sender_username in header:
                return card

        return None

    def create_offer_and_open_as_receiver(self):
        """
        Creates an offer as the sender, then logs in as the receiver
        and opens the Trades page.
        """
        self.create_trade_offer_through_gui()

        self.switch_to_receiver()

        self.open_trading_page()

        self.wait.until(
            lambda driver:
                self.find_incoming_trade_from(
                    self.SENDER_USERNAME
                ) is not None
        )

    # ==========================================================
    # Tests
    # ==========================================================

    def test_trading_page_opens(self):
        """
        Checks that the page with incoming trade offers opens successfully.
        """
        self.open_trading_page()

        self.assertEqual(
            self.driver.current_url,
            self.TRADING_URL
        )

        heading = self.driver.find_element(
            By.CSS_SELECTOR,
            "#incoming-trades h2"
        )

        self.assertEqual(
            heading.text.strip(),
            "Incoming trades"
        )

        self.assertTrue(
            self.driver.find_element(
                By.ID,
                "redirect"
            ).is_displayed()
        )

    def test_target_user_and_sticker_can_be_selected(self):
        """
        Checks:
        - choosing another user;
        - opening their profile;
        - choosing one of their owned stickers.
        """
        self.open_user_profile(
            self.RECEIVER_USERNAME
        )

        target_sticker_name = (
            self.choose_first_target_sticker()
        )

        self.assertIn(
            "/trade/new/",
            self.driver.current_url
        )

        chosen_card = self.driver.find_element(
            By.CSS_SELECTOR,
            ".chosen .sticker-cart"
        )

        self.assertIn(
            target_sticker_name,
            chosen_card.text
        )

    def test_own_sticker_can_be_selected(self):
        """
        After choosing the other user's sticker, checks that the user has
        their own stickers offered with a Select button.
        """
        self.open_user_profile(
            self.RECEIVER_USERNAME
        )

        self.choose_first_target_sticker()

        select_buttons = (
            self.get_own_sticker_select_buttons()
        )

        if not select_buttons:
            self.skipTest(
                "The logged-in user has no sticker to offer."
            )

        first_button = select_buttons[0]

        self.assertTrue(
            first_button.is_displayed()
        )

        self.assertEqual(
            first_button.text.strip(),
            "Select"
        )

        form = first_button.find_element(
            By.XPATH,
            "./ancestor::form[1]"
        )

        self.assertTrue(
            form.find_element(
                By.CSS_SELECTOR,
                "input[name='my_sticker_id']"
            ).get_attribute("value")
        )

    def test_trade_offer_can_be_sent(self):
        """
        Creates an offer through the GUI, logs in the receiver and checks
        that the offer is among the incoming offers.
        """
        self.create_offer_and_open_as_receiver()

        trade_card = self.find_incoming_trade_from(
            self.SENDER_USERNAME
        )

        self.assertIsNotNone(
            trade_card,
            "The sent offer is not displayed to the receiver."
        )

        header = trade_card.find_element(
            By.CLASS_NAME,
            "trade-header"
        )

        self.assertIn(
            self.SENDER_USERNAME,
            header.text
        )

        self.assertEqual(
            len(
                trade_card.find_elements(
                    By.CSS_SELECTOR,
                    "button.accept"
                )
            ),
            1
        )

        self.assertEqual(
            len(
                trade_card.find_elements(
                    By.CSS_SELECTOR,
                    "button.reject"
                )
            ),
            1
        )

    def test_trade_offer_can_be_accepted(self):
        """
        The receiver accepts the offer and checks:
        - display of the Trade accepted message;
        - removal of the offer from the list.
        """
        self.create_offer_and_open_as_receiver()

        trade_card = self.find_incoming_trade_from(
            self.SENDER_USERNAME
        )

        self.assertIsNotNone(trade_card)

        accept_button = trade_card.find_element(
            By.CSS_SELECTOR,
            "button.accept"
        )

        accept_button.click()

        self.wait.until(
            EC.url_to_be(self.TRADING_URL)
        )

        alert = self.wait.until(
            EC.visibility_of_element_located(
                (By.CSS_SELECTOR, ".alert.success")
            )
        )

        self.assertEqual(
            alert.text.strip(),
            "Trade accepted!"
        )

        self.assertIsNone(
            self.find_incoming_trade_from(
                self.SENDER_USERNAME
            ),
            "The accepted offer remained displayed in the list."
        )

    def test_trade_offer_can_be_rejected(self):
        """
        The receiver rejects the offer and checks that it disappears from the list.
        """
        self.create_offer_and_open_as_receiver()

        trade_card = self.find_incoming_trade_from(
            self.SENDER_USERNAME
        )

        self.assertIsNotNone(trade_card)

        reject_button = trade_card.find_element(
            By.CSS_SELECTOR,
            "button.reject"
        )

        reject_button.click()

        self.wait.until(
            EC.url_to_be(self.TRADING_URL)
        )

        self.wait.until(
            lambda driver:
                self.find_incoming_trade_from(
                    self.SENDER_USERNAME
                ) is None
        )

        self.assertIsNone(
            self.find_incoming_trade_from(
                self.SENDER_USERNAME
            ),
            "The rejected offer remained displayed in the list."
        )