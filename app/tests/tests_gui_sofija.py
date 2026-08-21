"""
    Author: Sofija Jovanović (2023/0018)

    Selenium WebDriver GUI tests for administrative functionality.
"""

import uuid
import os
import tempfile

from django.contrib.auth.models import User
from app.models import Collection, Sticker
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .base_gui_test import BaseTest
import shutil

class AdminGuiBaseTest(BaseTest):

    ADMIN_USERNAME = "admin"
    ADMIN_PASSWORD = "admin123"
    TEST_USER_PASSWORD = "StrongPass123!"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.BASE_URL = cls.live_server_url
        cls.INDEX_URL = f"{cls.BASE_URL}/"
        cls.REGISTER_URL = f"{cls.BASE_URL}/register/"
        cls.ADMIN_USERS_URL = (
            f"{cls.BASE_URL}/app-admin/users/"
        )
        cls.ADMIN_COLLECTIONS_URL = (
            f"{cls.BASE_URL}/app-admin/collections/"
        )
        cls.ADMIN_NEW_STICKER_URL = (
            f"{cls.BASE_URL}/app-admin/new-sticker/"
        )

    def setUp(self):
        super().setUp()

        self.wait = WebDriverWait(
            self.driver,
            10
        )

        User.objects.create_superuser(
            username=self.ADMIN_USERNAME,
            email="admin@example.com",
            password=self.ADMIN_PASSWORD
        )

    def unique_value(self, prefix):
        """
        Creates a unique username/email so the test can be run multiple
        times against the same development database.
        """
        return f"{prefix}_{uuid.uuid4().hex[:8]}"

    def register_regular_user(self):
        """
        Registers a new regular user through the user interface.

        Returns:
            tuple(username, email, password)
        """
        username = self.unique_value("selenium_admin_test")
        email = f"{username}@example.com"

        self.driver.get(self.REGISTER_URL)

        self.driver.find_element(
            By.NAME, "username"
        ).send_keys(username)

        self.driver.find_element(
            By.NAME, "email"
        ).send_keys(email)

        self.driver.find_element(
            By.NAME, "password"
        ).send_keys(self.TEST_USER_PASSWORD)

        self.driver.find_element(
            By.NAME, "confirmpass"
        ).send_keys(self.TEST_USER_PASSWORD)

        self.driver.find_element(
            By.CSS_SELECTOR, "button[type='submit']"
        ).click()

        self.wait.until(
            EC.url_to_be(self.INDEX_URL)
        )

        return username, email, self.TEST_USER_PASSWORD

    def login(self, username, password):
        """
        Logs in a user via the login form.
        """
        self.driver.get(self.INDEX_URL)

        username_input = self.wait.until(
            EC.visibility_of_element_located(
                (By.NAME, "username")
            )
        )

        password_input = self.wait.until(
            EC.visibility_of_element_located(
                (By.NAME, "password")
            )
        )

        username_input.clear()
        username_input.send_keys(username)

        password_input.clear()
        password_input.send_keys(password)

        self.wait.until(
            EC.element_to_be_clickable(
                (By.ID, "loginBtn")
            )
        ).click()

    def login_admin(self):
        """
        Logs in the administrator and waits for the Users page to open.
        """
        self.login(
            self.ADMIN_USERNAME,
            self.ADMIN_PASSWORD
        )

        self.wait.until(
            EC.url_to_be(self.ADMIN_USERS_URL)
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "table tbody")
            )
        )

    def login_regular_user(self, username, password):
        """
        Logs in a regular user and waits for the user dashboard.
        """
        self.login(username, password)

        self.wait.until(
            EC.url_contains("/dashboard/")
        )

    def get_user_rows(self):
        """
        Returns all rows from the users table.
        """
        return self.driver.find_elements(
            By.CSS_SELECTOR,
            "table tbody tr"
        )

    def find_user_row(self, username):
        """
        Finds the table row whose first cell contains the given username.
        """
        rows = self.driver.find_elements(
            By.XPATH,
            (
                "//table/tbody/tr"
                f"[td[1][normalize-space()='{username}']]"
            )
        )

        return rows[0] if rows else None

    def get_active_usernames(self):
        """
        Returns the usernames of users who have an active Block button.
        """
        usernames = []

        for row in self.get_user_rows():
            cells = row.find_elements(By.TAG_NAME, "td")

            if len(cells) != 2:
                continue

            block_buttons = row.find_elements(
                By.XPATH,
                ".//button[@type='submit' and normalize-space()='Block']"
            )

            if block_buttons:
                usernames.append(cells[0].text.strip())

        return usernames

    def get_blocked_usernames(self):
        """
        Returns the usernames of users who have a disabled Blocked button.
        """
        usernames = []

        for row in self.get_user_rows():
            cells = row.find_elements(By.TAG_NAME, "td")

            if len(cells) != 2:
                continue

            blocked_buttons = row.find_elements(
                By.CSS_SELECTOR,
                "button.blocked[disabled]"
            )

            if blocked_buttons:
                usernames.append(cells[0].text.strip())

        return usernames

    def block_user(self, username):
        """
        Clicks Block for the given user, accepts the confirm dialog
        and waits for the admin page to reload.
        """
        row = self.find_user_row(username)

        self.assertIsNotNone(
            row,
            f'User "{username}" was not found in the table.'
        )

        block_button = row.find_element(
            By.XPATH,
            ".//button[@type='submit' and normalize-space()='Block']"
        )

        block_button.click()

        confirmation = self.wait.until(
            EC.alert_is_present()
        )

        self.assertIn(
            username,
            confirmation.text
        )

        confirmation.accept()

        self.wait.until(
            EC.url_to_be(self.ADMIN_USERS_URL)
        )

        self.wait.until(
            lambda driver:
                username in self.get_blocked_usernames()
        )

class AdminUsersTests(AdminGuiBaseTest):

    def test_active_users_are_displayed(self):
        """
        Checks that a newly registered regular user is displayed
        in the table as an active user.
        """
        username, _, _ = self.register_regular_user()

        self.login_admin()

        active_usernames = self.get_active_usernames()

        self.assertIn(
            username,
            active_usernames
        )

        row = self.find_user_row(username)

        self.assertIsNotNone(row)

        block_button = row.find_element(
            By.XPATH,
            ".//button[normalize-space()='Block']"
        )

        self.assertTrue(block_button.is_displayed())
        self.assertTrue(block_button.is_enabled())

    def test_blocked_users_are_displayed(self):
        """
        Creates a regular user, blocks them and checks that they are displayed
        among the blocked users.
        """
        username, _, _ = self.register_regular_user()

        self.login_admin()
        self.block_user(username)

        blocked_usernames = self.get_blocked_usernames()

        self.assertIn(
            username,
            blocked_usernames
        )

        row = self.find_user_row(username)

        self.assertIsNotNone(row)

        blocked_button = row.find_element(
            By.CSS_SELECTOR,
            "button.blocked[disabled]"
        )

        self.assertEqual(
            blocked_button.text.strip(),
            "Blocked"
        )

        self.assertFalse(
            blocked_button.is_enabled()
        )

    def test_admin_is_not_displayed(self):
        """
        Checks that the administrator is not displayed in the table of
        regular active or blocked users.

        Does not check the whole page_source, since the administrator's
        username is displayed in the footer.
        """
        self.login_admin()

        active_usernames = self.get_active_usernames()
        blocked_usernames = self.get_blocked_usernames()

        self.assertNotIn(
            self.ADMIN_USERNAME,
            active_usernames
        )

        self.assertNotIn(
            self.ADMIN_USERNAME,
            blocked_usernames
        )

        admin_row = self.find_user_row(
            self.ADMIN_USERNAME
        )

        self.assertIsNone(admin_row)

class BlockUserTests(AdminGuiBaseTest):

    def test_admin_can_block_user(self):
        """
        Checks the whole GUI flow:
        - creating a regular user;
        - logging in the administrator;
        - clicking Block;
        - accepting the confirm dialog;
        - display of the Blocked status.
        """
        username, _, _ = self.register_regular_user()

        self.login_admin()
        self.block_user(username)

        row = self.find_user_row(username)

        self.assertIsNotNone(row)

        blocked_button = row.find_element(
            By.CSS_SELECTOR,
            "button.blocked[disabled]"
        )

        self.assertTrue(
            blocked_button.is_displayed()
        )

        self.assertEqual(
            blocked_button.text.strip(),
            "Blocked"
        )

    def test_blocked_user_disappears_from_active_users(self):
        """
        Checks that a blocked user is no longer found among
        the active users.
        """
        username, _, _ = self.register_regular_user()

        self.login_admin()

        self.assertIn(
            username,
            self.get_active_usernames()
        )

        self.block_user(username)

        self.assertNotIn(
            username,
            self.get_active_usernames()
        )

    def test_blocked_user_appears_in_blocked_list(self):
        """
        Checks that after being blocked, a user appears among
        the blocked users.
        """
        username, _, _ = self.register_regular_user()

        self.login_admin()

        self.assertNotIn(
            username,
            self.get_blocked_usernames()
        )

        self.block_user(username)

        self.assertIn(
            username,
            self.get_blocked_usernames()
        )

    def test_regular_user_cannot_access_block_page(self):
        """
        The application has no separate Block page. Blocking is a
        POST action available via the button on the admin Users page.

        So this test checks that a regular user cannot access the
        administrative Users page directly by URL.
        """
        username, _, password = self.register_regular_user()

        self.login_regular_user(
            username,
            password
        )

        self.driver.get(
            self.ADMIN_USERS_URL
        )

        self.wait.until(
            EC.text_to_be_present_in_element(
                (By.TAG_NAME, "body"),
                "Forbidden"
            )
        )

        body_text = self.driver.find_element(
            By.TAG_NAME, "body"
        ).text.strip()

        self.assertEqual(
            body_text,
            "Forbidden"
        )

        self.assertEqual(
            self.driver.current_url,
            self.ADMIN_USERS_URL
        )

class AdminCollectionsTests(AdminGuiBaseTest):

    def setUp(self):
        super().setUp()

        # Test data for the empty Django test database.
        self.planets_collection = Collection.objects.create(
            name="Planets",
            active=1
        )

        self.animals_collection = Collection.objects.create(
            name="Animals",
            active=0
        )

        self.common_sticker = Sticker.objects.create(
            name="Earth",
            rarity="common",
            src="earth.png",
            collection=self.planets_collection
        )

        self.rare_sticker = Sticker.objects.create(
            name="Mars",
            rarity="rare",
            src="mars.png",
            collection=self.planets_collection
        )

        self.epic_sticker = Sticker.objects.create(
            name="Saturn",
            rarity="epic",
            src="saturn.png",
            collection=self.animals_collection
        )

        self.login_admin()

        self.driver.get(
            self.ADMIN_COLLECTIONS_URL
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "form")
            )
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".sticker-box")
            )
        )

    def get_collection_boxes(self):
        return self.driver.find_elements(
            By.CSS_SELECTOR,
            ".sticker-box"
        )

    def get_collection_names(self):
        names = []

        for box in self.get_collection_boxes():
            heading = box.find_element(
                By.CSS_SELECTOR,
                ".collection-heading h2"
            )

            names.append(heading.text.strip())

        return names

    def get_collection_checkbox(self, collection_box):
        return collection_box.find_element(
            By.CSS_SELECTOR,
            "input[name='active_collections']"
        )

    def save_collection_changes(self):
        self.driver.find_element(
            By.XPATH,
            "//button[@type='submit' and "
            "normalize-space()='Save changes']"
        ).click()

        self.wait.until(
            EC.url_to_be(self.ADMIN_COLLECTIONS_URL)
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".sticker-box")
            )
        )

    def set_checkbox_state(self, checkbox, expected_state):
        """
        Toggles the checkbox only when its current state is not the one we want.
        """
        if checkbox.is_selected() != expected_state:
            checkbox.click()

    def test_collections_are_displayed(self):
        collection_boxes = self.get_collection_boxes()

        self.assertGreater(
            len(collection_boxes),
            0,
            "No collection is displayed on the admin page."
        )

        collection_names = self.get_collection_names()

        for name in collection_names:
            self.assertTrue(
                name,
                "A collection without a name is displayed."
            )

    def test_stickers_are_grouped_by_rarity(self):
        rarity_data = [
            ("common", "Common"),
            ("rare", "Rare"),
            ("epic", "Epic"),
        ]

        total_stickers = 0

        for rarity_class, expected_heading in rarity_data:
            cards = self.driver.find_elements(
                By.CSS_SELECTOR,
                f".sticker-cart.{rarity_class}"
            )

            total_stickers += len(cards)

            for card in cards:
                heading = card.find_element(
                    By.XPATH,
                    "./ancestor::div[contains("
                    "@class, 'sticker-container')][1]"
                    "/preceding-sibling::h3[1]"
                )

                actual_heading = heading.get_attribute(
                    "textContent"
                ).strip()

                self.assertEqual(
                    actual_heading,
                    expected_heading
                )

        self.assertGreater(
            total_stickers,
            0,
            "For this test, at least one sticker must exist in the database."
        )

    def test_collection_can_be_activated(self):
        collection_boxes = self.get_collection_boxes()

        unchecked_box = None
        collection_id = None

        for box in collection_boxes:
            checkbox = self.get_collection_checkbox(box)

            if not checkbox.is_selected():
                unchecked_box = checkbox
                collection_id = checkbox.get_attribute("value")
                break

        if unchecked_box is None:
            self.skipTest(
                "All collections are already active. "
                "This test requires at least one inactive collection."
            )

        unchecked_box.click()
        self.save_collection_changes()

        saved_checkbox = self.driver.find_element(
            By.CSS_SELECTOR,
            "input[name='active_collections']"
            f"[value='{collection_id}']"
        )

        self.assertTrue(
            saved_checkbox.is_selected(),
            "The collection did not remain active after saving."
        )

    def test_checkbox_state_is_preserved_after_save(self):
        """
        Records the initial state of all checkboxes, saves the form and checks
        that the same states are displayed after reloading.
        """
        original_states = {}

        checkboxes = self.driver.find_elements(
            By.CSS_SELECTOR,
            "input[name='active_collections']"
        )

        self.assertGreater(
            len(checkboxes),
            0,
            "No collection checkbox was found."
        )

        for checkbox in checkboxes:
            collection_id = checkbox.get_attribute("value")
            original_states[collection_id] = checkbox.is_selected()

        self.save_collection_changes()

        for collection_id, expected_state in original_states.items():
            checkbox = self.driver.find_element(
                By.CSS_SELECTOR,
                "input[name='active_collections']"
                f"[value='{collection_id}']"
            )

            self.assertEqual(
                checkbox.is_selected(),
                expected_state,
                f"The checkbox state of collection {collection_id} "
                "was not saved."
            )

class AdminNewStickerTests(AdminGuiBaseTest):

    def setUp(self):
        super().setUp()

        # Initial data for the empty test database.
        self.existing_collection = Collection.objects.create(
            name="Planets",
            active=1
        )

        self.login_admin()

        self.driver.get(
            self.ADMIN_NEW_STICKER_URL
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.ID, "stickerName")
            )
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "#collections option")
            )
        )

        self.temporary_files = []
        self.created_images = []
        self.created_directories = []

    def tearDown(self):

        for file_path in self.temporary_files:
            if os.path.exists(file_path):
                os.remove(file_path)

        for image_path in self.created_images:
            if os.path.exists(image_path):
                os.remove(image_path)

        for directory in self.created_directories:
            if os.path.isdir(directory):
                shutil.rmtree(directory)

        super().tearDown()

    # ==============================================================
    # Helper methods
    # ==============================================================

    def create_test_file(self, suffix=".png", content=b"test file"):
        """
        Creates a temporary file with a unique name.

        The view checks the file extension, but does not check whether the
        bytes are actually a valid PNG/JPG image.
        """
        file = tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False
        )

        file.write(content)
        file.close()

        self.temporary_files.append(file.name)

        return file.name

    def get_existing_collection_name(self):
        """
        Returns the name of the first existing collection from the datalist element.
        """
        options = self.driver.find_elements(
            By.CSS_SELECTOR,
            "#collections option"
        )

        if not options:
            self.skipTest(
                "For this test, at least one collection must exist in the database."
            )

        return options[0].get_attribute("value")

    def fill_form(
        self,
        name,
        collection,
        rarity="common",
        image_path=None
    ):
        name_input = self.driver.find_element(
            By.ID,
            "stickerName"
        )
        name_input.clear()

        if name:
            name_input.send_keys(name)

        collection_input = self.driver.find_element(
            By.ID,
            "collectionInput"
        )
        collection_input.clear()

        if collection:
            collection_input.send_keys(collection)

        rarity_select = Select(
            self.driver.find_element(
                By.ID,
                "raritySelect"
            )
        )

        if rarity is not None:
            rarity_select.select_by_value(rarity)

        if image_path is not None:
            file_input = self.driver.find_element(
                By.ID,
                "fileInput"
            )

            # The input has the HTML hidden attribute, so we reveal it for Selenium.
            self.driver.execute_script(
                """
                arguments[0].removeAttribute('hidden');
                arguments[0].style.display = 'block';
                """,
                file_input
            )

            file_input.send_keys(
                os.path.abspath(image_path)
            )

    def submit_form(self):
        self.driver.find_element(
            By.CSS_SELECTOR,
            "button.save-btn[type='submit']"
        ).click()

    def get_error_message(self):
        error = self.wait.until(
            EC.visibility_of_element_located(
                (By.ID, "error")
            )
        )

        return error.text.strip()

    def assert_server_error(self, expected_message):
        """
        Checks the error returned by the Django view.
        """
        self.wait.until(
            EC.url_to_be(self.ADMIN_NEW_STICKER_URL)
        )

        actual_message = self.get_error_message()

        self.assertIn(
            expected_message,
            actual_message
        )

    def assert_browser_rejected_field(self, field_id):
        """
        Checks HTML required validation.

        In these cases the browser does not send a POST request to the Django server.
        """
        field = self.driver.find_element(
            By.ID,
            field_id
        )

        is_valid = self.driver.execute_script(
            "return arguments[0].validity.valid;",
            field
        )

        validation_message = self.driver.execute_script(
            "return arguments[0].validationMessage;",
            field
        )

        self.assertFalse(is_valid)
        self.assertTrue(validation_message)

        self.assertEqual(
            self.driver.current_url,
            self.ADMIN_NEW_STICKER_URL
        )

    def wait_for_collections_page(self):
        """
        Waits for a successful redirect to the Collections page.

        If the view displayed an error, the test fails with a clear message.
        """
        self.wait.until(
            lambda driver:
                "/app-admin/collections/" in driver.current_url
                or len(driver.find_elements(By.ID, "error")) > 0
        )

        if "/app-admin/collections/" not in self.driver.current_url:
            error = self.driver.find_element(
                By.ID,
                "error"
            ).text

            self.fail(
                "Adding the sticker failed. "
                f"Displayed message: {error}"
            )

        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".sticker-box")
            )
        )

    def find_collection_box(self, collection_name):
        """
        Finds the div.sticker-box for a collection with the given name.
        """
        boxes = self.driver.find_elements(
            By.CSS_SELECTOR,
            ".sticker-box"
        )

        for box in boxes:
            heading = box.find_element(
                By.CSS_SELECTOR,
                ".collection-heading h2"
            )

            actual_name = heading.get_attribute(
                "textContent"
            ).replace("\xa0", "").strip()

            if actual_name == collection_name:
                return box

        return None

    def assert_sticker_exists(
        self,
        collection_name,
        sticker_name,
        expected_rarity=None
    ):
        collection_box = self.find_collection_box(
            collection_name
        )

        self.assertIsNotNone(
            collection_box,
            f'Collection "{collection_name}" was not found.'
        )

        sticker_images = collection_box.find_elements(
            By.CSS_SELECTOR,
            f'img[alt="{sticker_name}"]'
        )

        self.assertEqual(
            len(sticker_images),
            1,
            f'Sticker "{sticker_name}" was not found.'
        )

        if expected_rarity is not None:
            sticker_card = sticker_images[0].find_element(
                By.XPATH,
                "./ancestor::div[contains(@class, 'sticker-cart')][1]"
            )

            classes = sticker_card.get_attribute(
                "class"
            ).split()

            self.assertIn(
                expected_rarity,
                classes
            )

    def remember_created_image(self, collection_name, image_path):
        """
        Remembers the location of the image that Django will save in static/stickers.
        """

        filename = os.path.basename(image_path)

        destination = os.path.join(
            "static",
            "stickers",
            collection_name,
            filename
        )

        self.created_images.append(destination)

    def remember_created_directory(self, collection_name):
        self.created_directories.append(
            os.path.join(
                "static",
                "stickers",
                collection_name
            )
        )
    # ==============================================================
    # Successful addition
    # ==============================================================

    def test_add_new_sticker(self):
        collection_name = self.get_existing_collection_name()
        sticker_name = self.unique_value("selenium_sticker")
        image_path = self.create_test_file(".png")

        self.remember_created_image(
            collection_name,
            image_path
        )

        self.fill_form(
            name=sticker_name,
            collection=collection_name,
            rarity="common",
            image_path=image_path
        )

        self.submit_form()
        self.wait_for_collections_page()

        self.assert_sticker_exists(
            collection_name=collection_name,
            sticker_name=sticker_name,
            expected_rarity="common"
        )

    def test_create_new_collection(self):

        collection_name = self.unique_value(
            "selenium_collection"
        )
        sticker_name = self.unique_value(
            "selenium_new_collection_sticker"
        )
        image_path = self.create_test_file(".png")

        self.remember_created_image(
            collection_name,
            image_path
        )

        self.remember_created_directory(
            collection_name
        )

        self.fill_form(
            name=sticker_name,
            collection=collection_name,
            rarity="rare",
            image_path=image_path
        )

        self.submit_form()
        self.wait_for_collections_page()

        collection_box = self.find_collection_box(
            collection_name
        )

        self.assertIsNotNone(
            collection_box,
            "The new collection was not created."
        )

        self.assert_sticker_exists(
            collection_name=collection_name,
            sticker_name=sticker_name,
            expected_rarity="rare"
        )

    def test_add_to_existing_collection(self):
        collection_name = self.get_existing_collection_name()
        sticker_name = self.unique_value(
            "selenium_existing_collection"
        )
        image_path = self.create_test_file(".png")

        self.remember_created_image(
            collection_name,
            image_path
        )

        self.fill_form(
            name=sticker_name,
            collection=collection_name,
            rarity="epic",
            image_path=image_path
        )

        self.submit_form()
        self.wait_for_collections_page()

        self.assert_sticker_exists(
            collection_name=collection_name,
            sticker_name=sticker_name,
            expected_rarity="epic"
        )

    # ==============================================================
    # Required fields — HTML validation
    # ==============================================================

    def test_empty_name(self):
        collection_name = self.get_existing_collection_name()
        image_path = self.create_test_file(".png")

        self.fill_form(
            name="",
            collection=collection_name,
            rarity="common",
            image_path=image_path
        )

        self.submit_form()

        self.assert_browser_rejected_field(
            "stickerName"
        )

    def test_empty_collection(self):
        image_path = self.create_test_file(".png")

        self.fill_form(
            name=self.unique_value("empty_collection"),
            collection="",
            rarity="common",
            image_path=image_path
        )

        self.submit_form()

        self.assert_browser_rejected_field(
            "collectionInput"
        )

    def test_no_rarity_selected(self):
        collection_name = self.get_existing_collection_name()
        image_path = self.create_test_file(".png")

        self.fill_form(
            name=self.unique_value("no_rarity"),
            collection=collection_name,
            rarity="common",
            image_path=image_path
        )

        rarity_element = self.driver.find_element(
            By.ID,
            "raritySelect"
        )

        # There is no empty option in the HTML, so we set it manually.
        self.driver.execute_script(
            """
            arguments[0].value = '';
            arguments[0].dispatchEvent(
                new Event('change', {bubbles: true})
            );
            """,
            rarity_element
        )

        self.submit_form()

        self.assert_browser_rejected_field(
            "raritySelect"
        )

    def test_image_not_uploaded(self):
        collection_name = self.get_existing_collection_name()

        self.fill_form(
            name=self.unique_value("missing_image"),
            collection=collection_name,
            rarity="common",
            image_path=None
        )

        self.submit_form()

        self.assert_browser_rejected_field(
            "fileInput"
        )

    # ==============================================================
    # Django validation
    # ==============================================================

    def test_invalid_extension(self):
        collection_name = self.get_existing_collection_name()
        invalid_file = self.create_test_file(".txt")

        self.fill_form(
            name=self.unique_value("invalid_extension"),
            collection=collection_name,
            rarity="common",
            image_path=invalid_file
        )

        self.submit_form()

        self.assert_server_error(
            "Image must be one of"
        )

    def test_too_long_sticker_name(self):
        collection_name = self.get_existing_collection_name()
        image_path = self.create_test_file(".png")

        self.fill_form(
            name="S" * 51,
            collection=collection_name,
            rarity="common",
            image_path=image_path
        )

        self.submit_form()

        self.assert_server_error(
            "Sticker name is too long."
        )

    def test_too_long_collection_name(self):
        image_path = self.create_test_file(".png")

        self.fill_form(
            name=self.unique_value("long_collection"),
            collection="C" * 46,
            rarity="common",
            image_path=image_path
        )

        self.submit_form()

        self.assert_server_error(
            "Collection name is too long."
        )

    def test_invalid_collection_name(self):
        image_path = self.create_test_file(".png")

        self.fill_form(
            name=self.unique_value("invalid_collection"),
            collection="Invalid/Collection",
            rarity="common",
            image_path=image_path
        )

        self.submit_form()

        self.assert_server_error(
            "Collection name contains invalid characters."
        )

    def test_duplicate_sticker(self):
        collection_name = self.get_existing_collection_name()
        sticker_name = self.unique_value("duplicate_sticker")

        first_image = self.create_test_file(".png")
        second_image = self.create_test_file(".jpg")

        self.remember_created_image(
            collection_name,
            first_image
        )

        # First we successfully create the sticker.
        self.fill_form(
            name=sticker_name,
            collection=collection_name,
            rarity="common",
            image_path=first_image
        )

        self.submit_form()
        self.wait_for_collections_page()

        # We reopen the form.
        self.driver.get(
            self.ADMIN_NEW_STICKER_URL
        )

        self.wait.until(
            EC.presence_of_element_located(
                (By.ID, "stickerName")
            )
        )

        # Same name and same collection, but a different file.
        self.fill_form(
            name=sticker_name,
            collection=collection_name,
            rarity="rare",
            image_path=second_image
        )

        self.submit_form()

        self.assert_server_error(
            "already exists"
        )