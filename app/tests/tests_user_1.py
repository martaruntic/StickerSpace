"""
    Author: Sofija Jovanović (2023/0018)

    Django unit tests for the `user_views` controllers.
"""

import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from app.models import Collection, Sticker, HasSticker
from app.views.user_views import get_grouped_stickers


class GetGroupedStickersTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="john",
            password="password123"
        )

        self.collection = Collection.objects.create(
            name="Planets",
            active=1
        )

        self.common = Sticker.objects.create(
            name="Earth",
            rarity="common",
            src="earth.png",
            collection=self.collection
        )

        self.rare = Sticker.objects.create(
            name="Mars",
            rarity="rare",
            src="mars.png",
            collection=self.collection
        )

        self.epic = Sticker.objects.create(
            name="Saturn",
            rarity="epic",
            src="saturn.png",
            collection=self.collection
        )

    def test_returns_three_rarity_groups(self):
        grouped = get_grouped_stickers(self.user)

        self.assertEqual(len(grouped), 3)

        self.assertEqual(grouped[0]["rarity"], "common")
        self.assertEqual(grouped[1]["rarity"], "rare")
        self.assertEqual(grouped[2]["rarity"], "epic")

    def test_owned_sticker_has_quantity(self):
        HasSticker.objects.create(
            iduser=self.user,
            idsticker=self.common,
            quantity=3
        )

        grouped = get_grouped_stickers(self.user)

        earth = next(
            item for item in grouped[0]["items"]
            if item["name"] == "Earth"
        )

        self.assertEqual(earth["quantity"], 3)
        self.assertTrue(earth["owned"])

    def test_missing_sticker_has_quantity_zero(self):
        grouped = get_grouped_stickers(self.user)

        earth = next(
            item for item in grouped[0]["items"]
            if item["name"] == "Earth"
        )

        self.assertEqual(earth["quantity"], 0)
        self.assertFalse(earth["owned"])

    def test_returns_stickers_sorted(self):
        Sticker.objects.create(
            name="Venus",
            rarity="common",
            src="venus.png",
            collection=self.collection
        )

        Sticker.objects.create(
            name="Apple",
            rarity="common",
            src="apple.png",
            collection=self.collection
        )

        grouped = get_grouped_stickers(self.user)

        names = [item["name"] for item in grouped[0]["items"]]

        self.assertEqual(
            names,
            sorted(names)
        )

class ShowStickersTests(TestCase):

    def setUp(self):
        self.url = reverse("stickers")

        self.user = User.objects.create_user(
            username="john",
            password="password123"
        )

        self.collection = Collection.objects.create(
            name="Planets",
            active=1
        )

        self.sticker = Sticker.objects.create(
            name="Earth",
            rarity="common",
            src="earth.png",
            collection=self.collection
        )

        HasSticker.objects.create(
            iduser=self.user,
            idsticker=self.sticker,
            quantity=2
        )

    def test_login_required(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("index"), response.url)

    def test_logged_user_can_open_page(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "stickers.html")

    def test_context_contains_grouped_stickers(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertIn("grouped_stickers", response.context)

        grouped_stickers = response.context["grouped_stickers"]

        self.assertEqual(grouped_stickers[0]["rarity"], "common")
        self.assertEqual(grouped_stickers[0]["items"][0]["name"], "Earth")
        self.assertEqual(grouped_stickers[0]["items"][0]["quantity"], 2)
        self.assertTrue(grouped_stickers[0]["items"][0]["owned"])

class StickersDataTests(TestCase):

    def setUp(self):
        self.url = reverse("stickers_data")

        self.user = User.objects.create_user(
            username="john",
            password="password123"
        )

        self.collection = Collection.objects.create(
            name="Planets",
            active=1
        )

        self.sticker = Sticker.objects.create(
            name="Earth",
            rarity="common",
            src="earth.png",
            collection=self.collection
        )

        HasSticker.objects.create(
            iduser=self.user,
            idsticker=self.sticker,
            quantity=2
        )

    def test_login_required(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("index"), response.url)

    def test_returns_json(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"].split(";")[0],
            "application/json"
        )

    def test_json_contains_grouped_stickers(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        data = json.loads(response.content)

        self.assertIn("grouped_stickers", data)

        self.assertEqual(
            data["grouped_stickers"][0]["rarity"],
            "common"
        )

        self.assertEqual(
            data["grouped_stickers"][0]["items"][0]["name"],
            "Earth"
        )

        self.assertEqual(
            data["grouped_stickers"][0]["items"][0]["quantity"],
            2
        )

        self.assertTrue(
            data["grouped_stickers"][0]["items"][0]["owned"]
        )