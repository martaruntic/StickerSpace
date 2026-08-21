"""
    Author: Marta Runtić

    Django unit tests for the sticker trading controllers.
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from app.models import Collection, HasSticker, Sticker, Trade


def make_collection(name="TestCollection"):
    return Collection.objects.create(
        name=name,
        active=1
    )


def make_sticker(
    collection,
    name="TestSticker",
    rarity="common",
    src="test.png"
):
    return Sticker.objects.create(
        name=name,
        rarity=rarity,
        src=src,
        collection=collection
    )


def give_sticker(user, sticker, quantity=1):
    return HasSticker.objects.create(
        iduser=user,
        idsticker=sticker,
        quantity=quantity
    )


class ShowProfileTests(TestCase):

    def setUp(self):
        self.url = reverse("profile")

        self.user = User.objects.create_user(
            username="marta",
            password="pass123"
        )

        self.other_user = User.objects.create_user(
            username="dusica",
            password="pass123"
        )

    def test_logged_user_can_access_other_users_profile(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.url,
            {"user": self.other_user.username}
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "profile.html")

    def test_context_contains_selected_user(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.url,
            {"user": self.other_user.username}
        )

        self.assertIn("profile_user", response.context)
        self.assertEqual(
            response.context["profile_user"],
            self.other_user
        )

    def test_context_contains_grouped_stickers(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.url,
            {"user": self.other_user.username}
        )

        self.assertIn("grouped_stickers", response.context)

    def test_nonexistent_user_returns_404(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.url,
            {"user": "nonexistent_user"}
        )

        self.assertEqual(response.status_code, 404)

    def test_anonymous_user_redirects_to_login(self):
        response = self.client.get(
            self.url,
            {"user": self.other_user.username}
        )

        self.assertEqual(response.status_code, 302)


class SelectMyStickerTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="marta",
            password="pass123"
        )

        self.target_user = User.objects.create_user(
            username="dusica",
            password="pass123"
        )

        self.collection = make_collection(name="Planets")

        self.target_sticker = make_sticker(
            collection=self.collection,
            name="Mars",
            rarity="rare",
            src="mars.png"
        )

        give_sticker(
            self.target_user,
            self.target_sticker,
            quantity=1
        )

        self.url = reverse(
            "select_my_sticker",
            args=[
                self.target_user.id,
                self.target_sticker.idsticker
            ]
        )

    def test_page_is_displayed_when_target_owns_sticker(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "tradeMySticker.html"
        )

    def test_context_contains_target_user(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertIn("target_user", response.context)
        self.assertEqual(
            response.context["target_user"],
            self.target_user
        )

    def test_context_contains_target_sticker(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertIn("target_sticker", response.context)
        self.assertEqual(
            response.context["target_sticker"],
            self.target_sticker
        )

    def test_context_contains_target_sticker_image(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertIn(
            "target_sticker_image",
            response.context
        )
        self.assertEqual(
            response.context["target_sticker_image"],
            "stickers/Planets/mars.png"
        )

    def test_redirects_when_target_does_not_own_sticker(self):
        HasSticker.objects.filter(
            iduser=self.target_user,
            idsticker=self.target_sticker
        ).delete()

        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)

    def test_anonymous_user_redirects_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)


class CreateTradeTests(TestCase):

    def setUp(self):
        self.url = reverse("create_trade")

        self.sender = User.objects.create_user(
            username="marta",
            password="pass123"
        )

        self.receiver = User.objects.create_user(
            username="dusica",
            password="pass123"
        )

        self.collection = make_collection(name="Planets")

        self.sender_sticker = make_sticker(
            collection=self.collection,
            name="Earth",
            rarity="common",
            src="earth.png"
        )

        self.receiver_sticker = make_sticker(
            collection=self.collection,
            name="Mars",
            rarity="rare",
            src="mars.png"
        )

        give_sticker(
            self.sender,
            self.sender_sticker,
            quantity=1
        )

        give_sticker(
            self.receiver,
            self.receiver_sticker,
            quantity=1
        )

    def get_valid_post_data(self):
        return {
            "target_user_id": self.receiver.id,
            "target_sticker_id":
                self.receiver_sticker.idsticker,
            "my_sticker_id":
                self.sender_sticker.idsticker,
        }

    def test_get_request_redirects_to_search_profiles(self):
        self.client.force_login(self.sender)

        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            reverse("search_profiles")
        )

    def test_valid_post_creates_trade(self):
        self.client.force_login(self.sender)

        response = self.client.post(
            self.url,
            self.get_valid_post_data()
        )

        self.assertRedirects(
            response,
            reverse("search_profiles")
        )

        self.assertEqual(
            Trade.objects.count(),
            1
        )

    def test_created_trade_contains_correct_users(self):
        self.client.force_login(self.sender)

        self.client.post(
            self.url,
            self.get_valid_post_data()
        )

        trade = Trade.objects.get()

        self.assertEqual(
            trade.user_sender,
            self.sender
        )
        self.assertEqual(
            trade.user_receiver,
            self.receiver
        )

    def test_created_trade_contains_correct_stickers(self):
        self.client.force_login(self.sender)

        self.client.post(
            self.url,
            self.get_valid_post_data()
        )

        trade = Trade.objects.get()

        self.assertEqual(
            trade.sticker_sender,
            self.sender_sticker
        )
        self.assertEqual(
            trade.sticker_receiver,
            self.receiver_sticker
        )

    def test_trade_is_not_created_when_sender_does_not_own_sticker(self):
        HasSticker.objects.filter(
            iduser=self.sender,
            idsticker=self.sender_sticker
        ).delete()

        self.client.force_login(self.sender)

        response = self.client.post(
            self.url,
            self.get_valid_post_data()
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Trade.objects.count(),
            0
        )

    def test_trade_is_not_created_when_receiver_does_not_own_sticker(self):
        HasSticker.objects.filter(
            iduser=self.receiver,
            idsticker=self.receiver_sticker
        ).delete()

        self.client.force_login(self.sender)

        response = self.client.post(
            self.url,
            self.get_valid_post_data()
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Trade.objects.count(),
            0
        )

    def test_anonymous_user_redirects_to_login(self):
        response = self.client.post(
            self.url,
            self.get_valid_post_data()
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Trade.objects.count(),
            0
        )


class ShowTradingTests(TestCase):

    def setUp(self):
        self.url = reverse("trading")

        self.user = User.objects.create_user(
            username="marta",
            password="pass123"
        )

        self.other_user = User.objects.create_user(
            username="dusica",
            password="pass123"
        )

        self.collection = make_collection(name="Planets")

        self.sticker1 = make_sticker(
            collection=self.collection,
            name="Earth",
            rarity="common",
            src="earth.png"
        )

        self.sticker2 = make_sticker(
            collection=self.collection,
            name="Mars",
            rarity="rare",
            src="mars.png"
        )

    def test_logged_user_can_access_trading_page(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "trading.html"
        )

    def test_context_contains_trade_data(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertIn(
            "trade_data",
            response.context
        )

    def test_page_displays_only_received_trades(self):
        received_trade = Trade.objects.create(
            user_sender=self.other_user,
            user_receiver=self.user,
            sticker_sender=self.sticker1,
            sticker_receiver=self.sticker2,
            created_at=timezone.now()
        )

        sent_trade = Trade.objects.create(
            user_sender=self.user,
            user_receiver=self.other_user,
            sticker_sender=self.sticker2,
            sticker_receiver=self.sticker1,
            created_at=timezone.now()
        )

        self.client.force_login(self.user)

        response = self.client.get(self.url)

        trade_data = response.context["trade_data"]

        self.assertEqual(
            len(trade_data),
            1
        )
        self.assertEqual(
            trade_data[0]["trade"],
            received_trade
        )
        self.assertNotEqual(
            trade_data[0]["trade"],
            sent_trade
        )

    def test_trade_data_contains_correct_sticker_images(self):
        Trade.objects.create(
            user_sender=self.other_user,
            user_receiver=self.user,
            sticker_sender=self.sticker1,
            sticker_receiver=self.sticker2,
            created_at=timezone.now()
        )

        self.client.force_login(self.user)

        response = self.client.get(self.url)

        trade_data = response.context["trade_data"]

        self.assertEqual(
            trade_data[0]["give_img"],
            "stickers/Planets/mars.png"
        )
        self.assertEqual(
            trade_data[0]["receive_img"],
            "stickers/Planets/earth.png"
        )

    def test_anonymous_user_redirects_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)


class RespondToTradeTests(TestCase):

    def setUp(self):
        self.sender = User.objects.create_user(
            username="marta",
            password="pass123"
        )

        self.receiver = User.objects.create_user(
            username="dusica",
            password="pass123"
        )

        self.collection = make_collection(name="Planets")

        self.sender_sticker = make_sticker(
            collection=self.collection,
            name="Earth",
            rarity="common",
            src="earth.png"
        )

        self.receiver_sticker = make_sticker(
            collection=self.collection,
            name="Mars",
            rarity="rare",
            src="mars.png"
        )

        give_sticker(
            self.sender,
            self.sender_sticker,
            quantity=1
        )

        give_sticker(
            self.receiver,
            self.receiver_sticker,
            quantity=1
        )

        self.trade = Trade.objects.create(
            user_sender=self.sender,
            user_receiver=self.receiver,
            sticker_sender=self.sender_sticker,
            sticker_receiver=self.receiver_sticker,
            created_at=timezone.now()
        )

        self.url = reverse(
            "respond_to_trade",
            args=[self.trade.idtrade]
        )

    def test_reject_deletes_trade(self):
        self.client.force_login(self.receiver)

        response = self.client.post(
            self.url,
            {"action": "reject"}
        )

        self.assertRedirects(
            response,
            reverse("trading")
        )
        self.assertFalse(
            Trade.objects.filter(
                idtrade=self.trade.idtrade
            ).exists()
        )

    def test_reject_does_not_change_sticker_quantities(self):
        self.client.force_login(self.receiver)

        self.client.post(
            self.url,
            {"action": "reject"}
        )

        sender_quantity = HasSticker.objects.get(
            iduser=self.sender,
            idsticker=self.sender_sticker
        ).quantity

        receiver_quantity = HasSticker.objects.get(
            iduser=self.receiver,
            idsticker=self.receiver_sticker
        ).quantity

        self.assertEqual(
            sender_quantity,
            1
        )
        self.assertEqual(
            receiver_quantity,
            1
        )

    def test_accept_deletes_trade(self):
        self.client.force_login(self.receiver)

        response = self.client.post(
            self.url,
            {"action": "accept"}
        )

        self.assertRedirects(
            response,
            reverse("trading")
        )
        self.assertFalse(
            Trade.objects.filter(
                idtrade=self.trade.idtrade
            ).exists()
        )

    def test_accept_decreases_original_sticker_quantities(self):
        self.client.force_login(self.receiver)

        self.client.post(
            self.url,
            {"action": "accept"}
        )

        sender_original_quantity = HasSticker.objects.get(
            iduser=self.sender,
            idsticker=self.sender_sticker
        ).quantity

        receiver_original_quantity = HasSticker.objects.get(
            iduser=self.receiver,
            idsticker=self.receiver_sticker
        ).quantity

        self.assertEqual(
            sender_original_quantity,
            0
        )
        self.assertEqual(
            receiver_original_quantity,
            0
        )

    def test_accept_adds_received_stickers_to_users(self):
        self.client.force_login(self.receiver)

        self.client.post(
            self.url,
            {"action": "accept"}
        )

        sender_received_quantity = HasSticker.objects.get(
            iduser=self.sender,
            idsticker=self.receiver_sticker
        ).quantity

        receiver_received_quantity = HasSticker.objects.get(
            iduser=self.receiver,
            idsticker=self.sender_sticker
        ).quantity

        self.assertEqual(
            sender_received_quantity,
            1
        )
        self.assertEqual(
            receiver_received_quantity,
            1
        )

    def test_accept_exchanges_all_sticker_quantities_correctly(self):
        self.client.force_login(self.receiver)

        self.client.post(
            self.url,
            {"action": "accept"}
        )

        self.assertEqual(
            HasSticker.objects.get(
                iduser=self.sender,
                idsticker=self.sender_sticker
            ).quantity,
            0
        )

        self.assertEqual(
            HasSticker.objects.get(
                iduser=self.receiver,
                idsticker=self.receiver_sticker
            ).quantity,
            0
        )

        self.assertEqual(
            HasSticker.objects.get(
                iduser=self.sender,
                idsticker=self.receiver_sticker
            ).quantity,
            1
        )

        self.assertEqual(
            HasSticker.objects.get(
                iduser=self.receiver,
                idsticker=self.sender_sticker
            ).quantity,
            1
        )

    def test_trade_is_deleted_when_sender_no_longer_owns_sticker(self):
        HasSticker.objects.filter(
            iduser=self.sender,
            idsticker=self.sender_sticker
        ).delete()

        self.client.force_login(self.receiver)

        response = self.client.post(
            self.url,
            {"action": "accept"}
        )

        self.assertRedirects(
            response,
            reverse("trading")
        )
        self.assertFalse(
            Trade.objects.filter(
                idtrade=self.trade.idtrade
            ).exists()
        )
        self.assertFalse(
            HasSticker.objects.filter(
                iduser=self.receiver,
                idsticker=self.sender_sticker,
                quantity__gt=0
            ).exists()
        )

    def test_trade_is_deleted_when_receiver_no_longer_owns_sticker(self):
        HasSticker.objects.filter(
            iduser=self.receiver,
            idsticker=self.receiver_sticker
        ).delete()

        self.client.force_login(self.receiver)

        response = self.client.post(
            self.url,
            {"action": "accept"}
        )

        self.assertRedirects(
            response,
            reverse("trading")
        )
        self.assertFalse(
            Trade.objects.filter(
                idtrade=self.trade.idtrade
            ).exists()
        )
        self.assertFalse(
            HasSticker.objects.filter(
                iduser=self.sender,
                idsticker=self.receiver_sticker,
                quantity__gt=0
            ).exists()
        )

    def test_other_user_cannot_respond_to_trade(self):
        third_user = User.objects.create_user(
            username="sofija",
            password="pass123"
        )

        self.client.force_login(third_user)

        response = self.client.post(
            self.url,
            {"action": "accept"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Trade.objects.filter(
                idtrade=self.trade.idtrade
            ).exists()
        )

    def test_anonymous_user_redirects_to_login(self):
        response = self.client.post(
            self.url,
            {"action": "accept"}
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Trade.objects.filter(
                idtrade=self.trade.idtrade
            ).exists()
        )