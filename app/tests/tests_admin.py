"""
    Author: Sofija Jovanović (2023/0018)

    Django unit tests for the `admin_views` controllers.
"""

import os
from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from app.models import BlockList, Collection, Sticker


class ShowAdminUsersTest(TestCase):

    def setUp(self):
        self.url = reverse('admin_users')
        self.admin = User.objects.create_superuser(
            username='admin',
            password='admin123'
        )
        self.user = User.objects.create_user(
            username='john',
            password='password123'
        )
        self.blocked_user = BlockList.objects.create(
            username='blocked',
            email='blocked@example.com'
        )

    def test_admin_can_access_users_page(self):
        self.client.force_login(self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "admin/users.html")

    def test_regular_user_gets_403(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_context_contains_active_users(self):
        self.client.force_login(self.admin)

        response = self.client.get(self.url)

        self.assertIn("active_users", response.context)
        self.assertIn(self.user, response.context["active_users"])
        self.assertNotIn(self.admin, response.context["active_users"])


    def test_context_contains_blocked_users(self):
        self.client.force_login(self.admin)

        response = self.client.get(self.url)

        self.assertIn("blocked_users", response.context)
        self.assertIn(self.blocked_user, response.context["blocked_users"])

    def test_anonymous_user_redirects_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("index"), response.url)

class BlockUserTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="admin123"
        )

        self.regular_user = User.objects.create_user(
            username="john",
            email="john@example.com",
            password="password123"
        )

        self.other_user = User.objects.create_user(
            username="marko",
            email="marko@example.com",
            password="password123"
        )

        self.url = reverse("block_user", args=[self.regular_user.id])

    def test_admin_can_block_regular_user(self):
        self.client.force_login(self.admin)

        response = self.client.post(self.url)

        self.assertRedirects(response, reverse("admin_users"))
        self.assertTrue(
            BlockList.objects.filter(email="john@example.com").exists()
        )

    def test_blocked_user_is_removed_from_user_table(self):
        self.client.force_login(self.admin)
        self.client.post(self.url)
        self.assertFalse(
            User.objects.filter(username="john").exists()
        )

    def test_blocked_user_is_added_to_blocklist(self):
        self.client.force_login(self.admin)
        self.client.post(self.url)

        blocked_user = BlockList.objects.get(email="john@example.com")
        self.assertEqual(blocked_user.username, "john")

    def test_admin_cannot_block_himself(self):
        self.client.force_login(self.admin)

        url = reverse("block_user", args=[self.admin.id])
        response = self.client.post(url)

        self.assertRedirects(response, reverse("admin_users"))
        self.assertTrue(
            User.objects.filter(username="admin").exists()
        )
        self.assertFalse(
            BlockList.objects.filter(email="admin@example.com").exists()
        )

    def test_regular_user_gets_403(self):
        self.client.force_login(self.other_user)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 403)
        self.assertTrue(
            User.objects.filter(username="john").exists()
        )
        self.assertFalse(
            BlockList.objects.filter(email="john@example.com").exists()
        )

class ShowAdminCollectionsTests(TestCase):

    def setUp(self):
        self.url = reverse("admin_collections")

        self.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="admin123"
        )

        self.user = User.objects.create_user(
            username="john",
            email="john@example.com",
            password="password123"
        )

        self.collection1 = Collection.objects.create(
            name="Planets",
            active=1
        )

        self.collection2 = Collection.objects.create(
            name="Animals",
            active=1
        )

    def test_admin_can_access_collections(self):
        self.client.force_login(self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "admin/collections.html")

    def test_regular_user_gets_403(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_get_groups_stickers_by_rarity(self):
        self.client.force_login(self.admin)

        common_sticker = Sticker.objects.create(
            name="Earth",
            rarity="common",
            src="earth.png",
            collection=self.collection1
        )

        rare_sticker = Sticker.objects.create(
            name="Mars",
            rarity="rare",
            src="mars.png",
            collection=self.collection1
        )

        epic_sticker = Sticker.objects.create(
            name="Saturn",
            rarity="epic",
            src="saturn.png",
            collection=self.collection1
        )

        response = self.client.get(self.url)

        collections = response.context["collections"]
        planets_data = next(
            item for item in collections
            if item["collection"] == self.collection1
        )

        self.assertEqual(planets_data["collection"], self.collection1)
        self.assertIn(common_sticker, planets_data["stickers"]["common"])
        self.assertIn(rare_sticker, planets_data["stickers"]["rare"])
        self.assertIn(epic_sticker, planets_data["stickers"]["epic"])

    def test_post_activates_selected_collections(self):
        self.client.force_login(self.admin)

        self.collection1.active = 0
        self.collection1.save()

        response = self.client.post(self.url, {
            "active_collections": [self.collection1.idcollection]
        })

        self.collection1.refresh_from_db()

        self.assertRedirects(response, reverse("admin_collections"))
        self.assertEqual(self.collection1.active, 1)

    def test_post_deactivates_unselected_collections(self):
        self.client.force_login(self.admin)

        response = self.client.post(self.url, {
            "active_collections": [self.collection1.idcollection]
        })

        self.collection1.refresh_from_db()
        self.collection2.refresh_from_db()

        self.assertEqual(self.collection1.active, 1)
        self.assertEqual(self.collection2.active, 0)

class ShowAdminNewStickerTests(TestCase):

    def setUp(self):
        self.url = reverse("admin_new_sticker")

        self.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="admin123"
        )

        self.user = User.objects.create_user(
            username="john",
            email="john@example.com",
            password="password123"
        )

        self.collection = Collection.objects.create(
            name="Planets",
            active=1
        )

    def tearDown(self):
        folder = os.path.join(
            settings.BASE_DIR,
            "static",
            "stickers",
            "Planets"
        )

        for filename in ["earth_test.png", "earth_duplicate_test.png"]:
            path = os.path.join(folder, filename)
            if os.path.exists(path):
                os.remove(path)

    def test_admin_can_open_new_sticker_page(self):
        self.client.force_login(self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "admin/new-sticker.html")
        self.assertIn("collections", response.context)

    def test_regular_user_gets_403(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_valid_post_creates_new_sticker(self):
        self.client.force_login(self.admin)

        image = SimpleUploadedFile(
            "earth_test.png",
            b"fake image",
            content_type="image/png"
        )

        response = self.client.post(
            self.url,
            {
                "name": "Earth",
                "rarity": "common",
                "collection": "Planets",
                "image": image,
            }
        )

        self.assertRedirects(response, reverse("admin_collections"))

        self.assertTrue(
            Sticker.objects.filter(name="Earth").exists()
        )

    def test_invalid_extension_returns_error(self):
        self.client.force_login(self.admin)

        image = SimpleUploadedFile(
            "earth_test.txt",
            b"fake file",
            content_type="text/plain"
        )

        response = self.client.post(
            self.url,
            {
                "name": "Earth",
                "rarity": "common",
                "collection": "Planets",
                "image": image,
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Image must be one of")

    def test_duplicate_sticker_returns_error(self):
        Sticker.objects.create(
            name="Earth",
            rarity="common",
            src="earth.png",
            collection=self.collection
        )

        self.client.force_login(self.admin)

        image = SimpleUploadedFile(
            "earth_duplicate_test.png",
            b"fake image",
            content_type="image/png"
        )

        response = self.client.post(
            self.url,
            {
                "name": "Earth",
                "rarity": "common",
                "collection": "Planets",
                "image": image,
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already exists')