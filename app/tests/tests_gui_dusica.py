import unittest
import uuid

from django.contrib.auth.models import User
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from app.models import BlockList, Collection, Sticker, HasSticker
from tests.base_gui_test import BaseTest

class LoginTests(BaseTest):
    
    def setUp(self):
        super().setUp()
        User.objects.create_user(username="sofija", password="sofija123")
        User.objects.create_superuser(username="admin", password="admin123")

    #Successful login of a regular user
    def test_regular_user_login_success(self):
        self.driver.find_element(
            By.NAME,
            "username"
        ).send_keys("sofija")

        self.driver.find_element(
            By.NAME,
            "password"
        ).send_keys("sofija123")

        self.driver.find_element(
            By.CSS_SELECTOR,
            "button[type='submit']"
        ).click()

        WebDriverWait(self.driver, 10).until(
            EC.url_contains("/dashboard/")
        )

        self.assertIn(
            "/dashboard/",
            self.driver.current_url
        )

    #Wrong password
    def test_wrong_password(self):
        self.driver.find_element(
            By.NAME,
            "username"
        ).send_keys("sofija")

        self.driver.find_element(
            By.NAME,
            "password"
        ).send_keys("wrongpassword")

        self.driver.find_element(
            By.CSS_SELECTOR,
            "button[type='submit']"
        ).click()

        self.assertEqual(
            self.driver.current_url,
            self.live_server_url + "/"
        )

        self.assertIn(
            "Incorrect password",
            self.driver.page_source
        )

    #Non-existing user
    def test_non_existing_user(self):
        self.driver.find_element(
            By.NAME,
            "username"
        ).send_keys("abcdef")

        self.driver.find_element(
            By.NAME,
            "password"
        ).send_keys("abcdef")

        self.driver.find_element(
            By.CSS_SELECTOR,
            "button[type='submit']"
        ).click()

        self.assertIn(
            "User with this username does not exist",
            self.driver.page_source
        )

    #Empty username
    def test_empty_username(self):
        self.driver.find_element(
            By.NAME,
            "password"
        ).send_keys("sofija123")

        self.driver.find_element(
            By.CSS_SELECTOR,
            "button[type='submit']"
        ).click()


        error = WebDriverWait(self.driver, 10).until(
            EC.visibility_of_element_located((By.ID, "error"))
        )

        self.assertEqual(
            error.text,
            "All fields are required"
        )

        self.assertEqual(
            self.driver.current_url,
            self.live_server_url + "/"
        )

    #Empty password
    def test_empty_password(self):
        self.driver.find_element(
            By.NAME,
            "username"
        ).send_keys("sofija")

        self.driver.find_element(
            By.CSS_SELECTOR,
            "button[type='submit']"
        ).click()

        error = WebDriverWait(self.driver, 10).until(
            EC.visibility_of_element_located((By.ID, "error"))
        )

        self.assertEqual(
            error.text,
            "All fields are required"
        )

        self.assertEqual(
            self.driver.current_url,
            self.live_server_url + "/"
        )

    #Logout then repeat access
    def test_logout_then_dashboard_redirect(self):
        self.driver.find_element(
            By.NAME,
            "username"
        ).send_keys("sofija")

        self.driver.find_element(
            By.NAME,
            "password"
        ).send_keys("sofija123")

        self.driver.find_element(
            By.CSS_SELECTOR,
            "button[type='submit']"
        ).click()

        WebDriverWait(self.driver, 10).until(
            EC.url_contains("/dashboard/")
        )

        self.driver.get(
            f"{self.live_server_url}/logout/"
        )

        self.driver.get(
            f"{self.live_server_url}/dashboard/"
        )

        self.assertIn("?next=/dashboard/", self.driver.current_url)

    #Administrator login
    def test_admin_login_success(self):
        self.driver.find_element(
            By.NAME,
            "username"
        ).send_keys("admin")

        self.driver.find_element(
            By.NAME,
            "password"
        ).send_keys("admin123")

        self.driver.find_element(
            By.CSS_SELECTOR,
            "button[type='submit']"
        ).click()

        WebDriverWait(self.driver, 10).until(
            EC.url_contains("/app-admin/users/")
        )

        self.assertIn(
            "/app-admin/users/",
            self.driver.current_url
        )



class RegistrationTests(BaseTest):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.BASE_URL = cls.live_server_url
        cls.INDEX_URL = f"{cls.BASE_URL}/"
        cls.REGISTER_URL = f"{cls.BASE_URL}/register/"

    BLOCKED_USERNAME = "user"
    BLOCKED_EMAIL = "user@gmail.com"

    def setUp(self):
        super().setUp()
        BlockList.objects.create(username=self.BLOCKED_USERNAME, email=self.BLOCKED_EMAIL)
        self.driver.get(self.REGISTER_URL)
        self.wait = WebDriverWait(self.driver, 10)

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    def unique_value(self, prefix):
        """
        Creates a unique value so tests don't fail when re-run
        due to an already-existing username or email.
        """
        return f"{prefix}_{uuid.uuid4().hex[:8]}"

    def fill_registration_form( self, username, email, password, confirm_password):

        self.driver.find_element(
            By.NAME, "username"
        ).send_keys(username)

        self.driver.find_element(
            By.NAME, "email"
        ).send_keys(email)

        self.driver.find_element(
            By.NAME, "password"
        ).send_keys(password)

        self.driver.find_element(
            By.NAME, "confirmpass"
        ).send_keys(confirm_password)

    def submit_form(self):

        self.driver.find_element(
            By.CSS_SELECTOR,
            "button[type='submit']"
        ).click()

    def register(self, username, email, password="StrongPass123!", confirm_password="StrongPass123!"):

        self.fill_registration_form(
            username,
            email,
            password,
            confirm_password,
        )
        self.submit_form()

    def get_error_message(self):

        error = self.wait.until(
            EC.visibility_of_element_located((By.ID, "error"))
        )
        return error.text

    def assert_registration_error(self, expected_message):

        self.assertEqual(
            self.driver.current_url,
            self.REGISTER_URL
        )
        self.assertEqual(
            self.get_error_message(),
            expected_message
        )

    def assert_invalid_email_rejected_by_browser(self):
        email_input = self.driver.find_element(By.NAME, "email")

        is_valid = self.driver.execute_script(
            "return arguments[0].validity.valid;",
            email_input
        )

        validation_message = self.driver.execute_script(
            "return arguments[0].validationMessage;",
            email_input
        )

        self.assertFalse(is_valid)
        self.assertTrue(validation_message)
        self.assertEqual(
            self.driver.current_url,
            self.REGISTER_URL
        )


    # ------------------------------------------------------------------
    # Successful registration
    # ------------------------------------------------------------------

    def test_successful_registration(self):

        username = self.unique_value("selenium_user")
        email = f"{username}@example.com"

        self.register(
            username=username,
            email=email
        )

        self.wait.until(
            EC.url_to_be(self.INDEX_URL)
        )

        self.assertEqual(
            self.driver.current_url,
            self.INDEX_URL
        )

        # Check that the newly created user can log in.
        self.driver.find_element(
            By.NAME, "username"
        ).send_keys(username)

        self.driver.find_element(
            By.NAME, "password"
        ).send_keys("StrongPass123!")

        self.driver.find_element(
            By.ID, "loginBtn"
        ).click()

        self.wait.until(
            EC.url_contains("/dashboard/")
        )

        self.assertIn(
            "/dashboard/",
            self.driver.current_url
        )

    # ------------------------------------------------------------------
    # Required fields
    # ------------------------------------------------------------------

    def test_empty_username(self):

        self.register(
            username="",
            email="empty_username@example.com"
        )

        self.assert_registration_error(
            "All fields are required"
        )

    def test_empty_email(self):

        self.register(
            username=self.unique_value("empty_email"),
            email=""
        )

        self.assert_registration_error(
            "All fields are required"
        )

    def test_empty_password(self):

        username = self.unique_value("empty_password")

        self.register(
            username=username,
            email=f"{username}@example.com",
            password="",
            confirm_password="StrongPass123!"
        )

        self.assert_registration_error(
            "All fields are required"
        )

    def test_empty_confirm_password(self):

        username = self.unique_value("empty_confirm")

        self.register(
            username=username,
            email=f"{username}@example.com",
            password="StrongPass123!",
            confirm_password=""
        )

        self.assert_registration_error(
            "All fields are required"
        )

    # ------------------------------------------------------------------
    # Existing username and email
    # ------------------------------------------------------------------

    def test_existing_username(self):

        username = self.unique_value("existing_username")
        first_email = f"{username}_first@example.com"
        second_email = f"{username}_second@example.com"

        # The first registration creates the user.
        self.register(username, first_email)

        self.wait.until(
            EC.url_to_be(self.INDEX_URL)
        )

        # Go back to registration and use the same username.
        self.driver.get(self.REGISTER_URL)

        self.register(
            username=username,
            email=second_email
        )

        self.assert_registration_error(
            "Username already exists"
        )

    def test_existing_email(self):

        first_username = self.unique_value("first_user")
        second_username = self.unique_value("second_user")
        email = f"{first_username}@example.com"

        # The first registration creates a user with the given email.
        self.register(first_username, email)

        self.wait.until(
            EC.url_to_be(self.INDEX_URL)
        )

        self.driver.get(self.REGISTER_URL)

        # New username, but the same email.
        self.register(second_username, email)

        self.assert_registration_error(
            "Email already exists"
        )

    # ------------------------------------------------------------------
    # BlockList
    # ------------------------------------------------------------------

    def test_blocked_email(self):

        """
        Precondition:
        BLOCKED_EMAIL must exist in the app_blocklist table.
        """
        username = self.unique_value("blocked_email_test")

        self.register(
            username=username,
            email=self.BLOCKED_EMAIL
        )

        self.assert_registration_error(
            "This email is blocked"
        )

    def test_blocked_username_can_be_reused_with_different_email(self):

        """
        Preconditions:
        1. BLOCKED_USERNAME exists in the BlockList table.
        2. A user with that username no longer exists in the auth_user table.
        3. The block is checked only by email.
        """
        new_email = (
            f"{self.unique_value('reused_blocked_username')}@example.com"
        )

        self.register(
            username=self.BLOCKED_USERNAME,
            email=new_email
        )

        self.wait.until(
            EC.url_to_be(self.INDEX_URL)
        )

        self.assertEqual(
            self.driver.current_url,
            self.INDEX_URL
        )

    # ------------------------------------------------------------------
    # Email validation
    # ------------------------------------------------------------------

    def test_email_without_at_sign(self):
        username = self.unique_value("email_no_at")

        self.register(
            username=username,
            email="invalid-email.com"
        )

        self.assert_invalid_email_rejected_by_browser()

    def test_email_without_domain(self):
        username = self.unique_value("email_no_domain")

        self.register(
            username=username,
            email="user@"
        )

        self.assert_invalid_email_rejected_by_browser()

    def test_invalid_email_format(self):
        username = self.unique_value("invalid_email")

        self.register(
            username=username,
            email="@example.com"
        )

        self.assert_invalid_email_rejected_by_browser()

    # ------------------------------------------------------------------
    # Password validation
    # ------------------------------------------------------------------

    def test_password_and_confirm_password_do_not_match(self):

        username = self.unique_value("password_mismatch")

        self.register(
            username=username,
            email=f"{username}@example.com",
            password="StrongPass123!",
            confirm_password="DifferentPass123!"
        )

        self.assert_registration_error(
            "Passwords do not match"
        )

    def test_password_is_too_short(self):

        username = self.unique_value("short_password")

        self.register(
            username=username,
            email=f"{username}@example.com",
            password="Ab1!",
            confirm_password="Ab1!"
        )

        self.assert_registration_error(
            "This password is too short. "
            "It must contain at least 8 characters."
        )

    def test_password_is_entirely_numeric(self):

        username = self.unique_value("numeric_password")

        self.register(
            username=username,
            email=f"{username}@example.com",
            password="8392047615",
            confirm_password="8392047615"
        )

        self.assert_registration_error(
            "This password is entirely numeric."
        )

    def test_password_is_too_common(self):

        username = self.unique_value("common_password")

        self.register(
            username=username,
            email=f"{username}@example.com",
            password="password",
            confirm_password="password"
        )

        self.assert_registration_error(
            "This password is too common."
        )

    def test_password_is_similar_to_username(self):
        username = self.unique_value("similaruser")

        self.register(
            username=username,
            email=f"{username}@example.com",
            password=username,
            confirm_password=username
        )

        self.assert_registration_error(
            "The password is too similar to the username."
        )


class LogoutTests(BaseTest):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.BASE_URL = cls.live_server_url

        cls.INDEX_URL = f"{cls.BASE_URL}/"
        cls.DASHBOARD_URL = f"{cls.BASE_URL}/dashboard/"
        cls.STICKERS_URL = f"{cls.BASE_URL}/stickers/"
        cls.LEADERBOARD_URL = f"{cls.BASE_URL}/leaderboard/"
        cls.PROFILE_URL = f"{cls.BASE_URL}/profile/?user=marta"
        cls.TRADING_URL = f"{cls.BASE_URL}/trading/"

        cls.ADMIN_USERS_URL = f"{cls.BASE_URL}/app-admin/users/"
        cls.ADMIN_COLLECTIONS_URL = f"{cls.BASE_URL}/app-admin/collections/"
        cls.ADMIN_NEW_STICKER_URL = f"{cls.BASE_URL}/app-admin/new-sticker/"

    USERNAME = "sofija"
    PASSWORD = "sofija123"

    ADMIN_USERNAME = "admin"
    ADMIN_PASSWORD = "admin123"

    def setUp(self):
        super().setUp()
        User.objects.create_user(username=self.USERNAME, password=self.PASSWORD)
        User.objects.create_user(username="marta", password="marta123")
        User.objects.create_superuser(username=self.ADMIN_USERNAME, password=self.ADMIN_PASSWORD)
        self.wait = WebDriverWait(self.driver, 10)

    def login_user(self):
        self.driver.get(self.INDEX_URL)

        self.driver.find_element(
            By.NAME, "username"
        ).send_keys(self.USERNAME)

        self.driver.find_element(
            By.NAME, "password"
        ).send_keys(self.PASSWORD)

        self.driver.find_element(
            By.ID, "loginBtn"
        ).click()

        self.wait.until(
            EC.url_contains("/dashboard/")
        )

    def login_admin(self):
        self.driver.get(self.INDEX_URL)

        self.driver.find_element(
            By.NAME, "username"
        ).send_keys(self.ADMIN_USERNAME)

        self.driver.find_element(
            By.NAME, "password"
        ).send_keys(self.ADMIN_PASSWORD)

        self.driver.find_element(
            By.ID, "loginBtn"
        ).click()

        self.wait.until(
            EC.url_contains("/app-admin/users/")
        )

    def logout_and_verify(self):
        logout = self.wait.until(
            EC.element_to_be_clickable(
                (By.PARTIAL_LINK_TEXT, "Logout")
            )
        )

        self.driver.execute_script(
            "arguments[0].click();",
            logout
        )

        self.wait.until(
            EC.url_to_be(self.INDEX_URL)
        )

        self.assertEqual(
            self.driver.current_url,
            self.INDEX_URL
        )

        self.assertTrue(
            self.driver.find_element(
                By.NAME,
                "username"
            ).is_displayed()
        )

        self.assertTrue(
            self.driver.find_element(
                By.NAME,
                "password"
            ).is_displayed()
        )

    def test_logout_from_dashboard(self):
        self.login_user()
        self.driver.get(self.DASHBOARD_URL)
        self.logout_and_verify()

    def test_logout_from_stickers(self):
        self.login_user()
        self.driver.get(self.STICKERS_URL)
        self.logout_and_verify()

    def test_logout_from_leaderboard(self):
        self.login_user()
        self.driver.get(self.LEADERBOARD_URL)
        self.logout_and_verify()

    def test_logout_from_profile(self):
        self.login_user()
        self.driver.get(self.PROFILE_URL)
        self.logout_and_verify()

    def test_logout_from_trading(self):
        self.login_user()
        self.driver.get(self.TRADING_URL)
        self.logout_and_verify()

    def test_logout_from_admin_users(self):
        self.login_admin()
        self.driver.get(self.ADMIN_USERS_URL)
        self.logout_and_verify()

    def test_logout_from_admin_collections(self):
        self.login_admin()
        self.driver.get(self.ADMIN_COLLECTIONS_URL)
        self.logout_and_verify()

    def test_logout_from_admin_new_sticker(self):
        self.login_admin()
        self.driver.get(self.ADMIN_NEW_STICKER_URL)
        self.logout_and_verify()

    def test_dashboard_is_not_accessible_after_logout(self):
        self.login_user()

        self.driver.get(self.DASHBOARD_URL)

        self.logout_and_verify()

        self.driver.get(self.DASHBOARD_URL)

        self.wait.until(
            EC.url_contains("?next=/dashboard/")
        )

        self.assertEqual(
            self.driver.current_url,
            f"{self.INDEX_URL}?next=/dashboard/"
        )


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

    USERNAME = "sofija"
    EMAIL = "sofija@gmail.com"
    PASSWORD = "sofija123"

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


class UserStickersTests(UserGuiBaseTest):

    def setUp(self):
        super().setUp()
        user2 = User.objects.get(username=self.USERNAME)
        collection = Collection.objects.create(name='Planets', active=1)

        sticker1 = Sticker.objects.create(name='Earth', rarity='common', src='earth.png', collection=collection)
        sticker2 = Sticker.objects.create(name='Mars', rarity='rare', src='mars.png', collection=collection)
        sticker5 = Sticker.objects.create(name='Mercury', rarity='rare', src='mercury.png', collection=collection)

        HasSticker.objects.create(iduser_id=user2.id, idsticker_id=sticker1.idsticker, quantity=3)
        HasSticker.objects.create(iduser_id=user2.id, idsticker_id=sticker5.idsticker, quantity=5)

        self.driver.get(self.STICKERS_URL)

        self.wait.until(
            EC.presence_of_element_located(
                (By.CLASS_NAME, "sticker-box")
            )
        )

    def get_sticker_cards(self):
        return self.driver.find_elements(
            By.CSS_SELECTOR,
            ".sticker-cart"
        )

    def test_all_stickers_are_displayed(self):
        """
        Checks that all three rarity groups are displayed
        and that at least one sticker exists.
        """

        self.assertIn(
            "Common",
            self.driver.page_source
        )

        self.assertIn(
            "Rare",
            self.driver.page_source
        )

        self.assertIn(
            "Epic",
            self.driver.page_source
        )

        cards = self.get_sticker_cards()

        self.assertGreater(
            len(cards),
            0,
            "No sticker is displayed."
        )

    def test_owned_sticker_is_not_marked_as_missing(self):
        """
        An owned sticker should have the clickable class,
        not missing-sticker.
        """

        owned_images = self.driver.find_elements(
            By.CSS_SELECTOR,
            ".sticker-cart img.clickable"
        )

        self.assertGreater(
            len(owned_images),
            0,
            "There is no owned sticker in the database."
        )

        for image in owned_images:

            classes = image.get_attribute(
                "class"
            ).split()

            self.assertIn(
                "clickable",
                classes
            )

            self.assertNotIn(
                "missing-sticker",
                classes
            )

    def test_unowned_sticker_is_marked_as_missing(self):
        """
        An unowned sticker must have the missing-sticker class.
        """

        missing_images = self.driver.find_elements(
            By.CSS_SELECTOR,
            ".sticker-cart img.missing-sticker"
        )

        self.assertGreater(
            len(missing_images),
            0,
            "There is no missing sticker in the database."
        )

        for image in missing_images:

            classes = image.get_attribute(
                "class"
            ).split()

            self.assertIn(
                "missing-sticker",
                classes
            )

            self.assertNotIn(
                "clickable",
                classes
            )

    def test_correct_quantity_is_displayed(self):
        """
        Every sticker must have its quantity displayed
        in the format x0, x1, x2...
        """

        cards = self.get_sticker_cards()

        self.assertGreater(
            len(cards),
            0
        )

        for card in cards:

            count = card.find_element(
                By.CLASS_NAME,
                "count"
            ).text.strip()

            self.assertRegex(
                count,
                r"^x\d+$"
            )

    def test_export_button_exists_only_for_owned_stickers(self):
        """
        Checks that every owned sticker has an Export button,
        while an unowned sticker does not have that button.
        """

        cards = self.get_sticker_cards()

        self.assertGreater(
            len(cards),
            0,
            "No sticker is displayed."
        )

        for card in cards:
            image = card.find_element(
                By.CSS_SELECTOR,
                ".img-wrapper img"
            )

            image_classes = image.get_attribute(
                "class"
            ).split()

            export_buttons = card.find_elements(
                By.CLASS_NAME,
                "export-btn"
            )

            if "clickable" in image_classes:
                self.assertEqual(
                    len(export_buttons),
                    1,
                    "The owned sticker does not have exactly one Export button."
                )

                self.assertTrue(
                    export_buttons[0].is_displayed()
                )

                self.assertEqual(
                    export_buttons[0].text.strip(),
                    "Export"
                )

            elif "missing-sticker" in image_classes:
                self.assertEqual(
                    len(export_buttons),
                    0,
                    "The unowned sticker should not have an Export button."
                )

            else:
                self.fail(
                    "The sticker image has neither the clickable nor the missing-sticker class."
                )

