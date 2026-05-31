import os
import time
import unittest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "echoserver.settings")

import django
django.setup()

from django.contrib.auth.hashers import make_password
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from echo.models import AppUser, Book


BASE_URL = "http://127.0.0.1:8000"


class BookStoreSeleniumTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        AppUser.objects.update_or_create(
            login="admin",
            defaults={
                "password": make_password("admin123"),
                "email": "admin@mail.ru",
                "role": "admin",
            }
        )

        AppUser.objects.update_or_create(
            login="testuser123",
            defaults={
                "password": make_password("user123"),
                "email": "testuser@mail.ru",
                "role": "user",
            }
        )

        Book.objects.update_or_create(
            title="Selenium дорогая книга",
            defaults={
                "author": "Тестовый автор",
                "price": 999,
            }
        )

        Book.objects.update_or_create(
            title="Selenium дешёвая книга",
            defaults={
                "author": "Тестовый автор",
                "price": 100,
            }
        )

        options = Options()
        cls.driver = webdriver.Edge(options=options)
        cls.driver.maximize_window()
        cls.wait = WebDriverWait(cls.driver, 10)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()
        super().tearDownClass()

    def login_as_admin(self):
        driver = self.driver

        driver.get(BASE_URL + "/logout/")
        time.sleep(1)

        driver.get(BASE_URL + "/login/")
        time.sleep(1)

        login_input = self.wait.until(
            EC.presence_of_element_located((By.NAME, "login"))
        )
        password_input = driver.find_element(By.NAME, "password")

        login_input.clear()
        login_input.send_keys("admin")

        password_input.clear()
        password_input.send_keys("admin123")

        driver.find_element(By.TAG_NAME, "form").submit()

        time.sleep(2)

        driver.get(BASE_URL + "/")
        time.sleep(1)

    def test_01_admin_login(self):
        self.login_as_admin()

        page_text = self.driver.find_element(By.TAG_NAME, "body").text

        self.assertIn("admin", page_text)
        self.assertIn("Администратор", page_text)

    def test_02_search_books_by_price(self):
        self.login_as_admin()

        driver = self.driver
        driver.get(BASE_URL + "/")

        inputs = driver.find_elements(By.TAG_NAME, "input")
        visible_inputs = [
            item for item in inputs
            if item.is_displayed() and item.get_attribute("type") != "hidden"
        ]

        search_input = visible_inputs[0]
        min_price_input = visible_inputs[1]

        search_input.clear()
        search_input.send_keys("Selenium")

        min_price_input.clear()
        min_price_input.send_keys("800")

        driver.find_element(By.XPATH, "//button[contains(text(), 'Найти')]").click()

        time.sleep(1)

        page_text = driver.find_element(By.TAG_NAME, "body").text

        self.assertIn("Selenium дорогая книга", page_text)
        self.assertNotIn("Selenium дешёвая книга", page_text)

    def test_03_profile_page_open(self):
        self.login_as_admin()

        driver = self.driver
        driver.get(BASE_URL + "/")

        profile_link = self.wait.until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Личный кабинет"))
        )
        profile_link.click()

        page_text = self.wait.until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        ).text

        self.assertIn("Личный кабинет", page_text)
        self.assertIn("admin", page_text)


if __name__ == "__main__":
    unittest.main()