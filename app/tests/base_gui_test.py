"""
    Author: Mihajlo Sićović (2023/0029)

    Base GUI test class from which all others are derived.
"""

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options


class BaseTest(StaticLiveServerTestCase):

    def setUp(self):
        options = Options()

        # Disable the "Save password?" prompt
        prefs = {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            "profile.password_manager_leak_detection": False,
        }
        options.add_experimental_option("prefs", prefs)

        # Disable the built-in password manager and "leak detection" components
        options.add_argument(
            "--disable-features=PasswordLeakDetection,PasswordManagerOnboarding,AutofillServerCommunication")

        # (optional, useful in CI environments)
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-save-password-bubble")

        self.driver = webdriver.Chrome(
            service=Service(
                ChromeDriverManager().install()
            ),
            options=options
        )

        self.driver.maximize_window()

        self.driver.get(self.live_server_url)

    def tearDown(self):
        self.driver.quit()
        super().tearDown()