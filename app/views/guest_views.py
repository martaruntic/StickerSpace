"""
    Author: Mihajlo Sićović (2023/0029), Sofija Jovanović (2023/0018)

    This module contains Django view functions for guests.
"""

from django.shortcuts import render, redirect
from django.utils import timezone
from datetime import timedelta
from app.models import Sticker, Leaderboard


def show_guest_dashboard(request):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        Shows the game to the guest.
        An admin and a logged-in user will be redirected
        to their respective pages.

        **Template:**

        :template:`guest/dashboard.html`
    """
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect("admin_users")
        else:
            return redirect("dashboard")

    return render(request, "guest/dashboard.html")


def show_guest_leaderboard(request):
    """
        Author: Sofija Jovanović (2023/0018)
        Changes: Dušica Tasić (2023/0429)

        **Description:**

        Displays the leaderboard for guests.

        Allows filtering results by:
        - time period (Today, Week, All time);
        - game difficulty (Easy, Medium, Hard).

        Results are fetched from the database, filtered according to the
        selected parameters and displayed sorted in descending order by
        the number of points scored.

        If the user is already logged in:
        - an administrator is redirected to the admin panel;
        - a regular user to the user dashboard.

        **Template:**

        :template:`guest/leaderboard.html`
    """

    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect("admin_users")
        else:
            return redirect("dashboard")

    period = request.GET.get("period", "all")
    difficulty = request.GET.get("difficulty", "normal")

    leaderboard = Leaderboard.objects.all()

    if period == "today":
        today = timezone.now().date()
        leaderboard = leaderboard.filter(finished_at__date=today)

    elif period == "week":
        week_ago = timezone.now() - timedelta(days=7)
        leaderboard = leaderboard.filter(finished_at__gte=week_ago)

    leaderboard = leaderboard.filter(difficulty=difficulty.lower())

    leaderboard = leaderboard.order_by("-score")[:100]
    context = {
        "leaderboard": leaderboard,
        "period": period,
        "difficulty": difficulty,
    }
    return render(request, "guest/leaderboard.html", context)



def show_guest_stickers(request):
    """
        Author: Sofija Jovanović (2023/0018)

        **Description:**

        Displays the sticker collection available to guests.

        Fetches all stickers from the database and groups them by rarity:
        - common;
        - rare;
        - epic.

        If the user is already logged in:
        - an administrator is redirected to the admin panel;
        - a regular user to the user dashboard.

        **Template:**

        :template:`guest/stickers.html`
    """

    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect("admin_users")
        else:
            return redirect("dashboard")

    context = {
        "common_stickers": Sticker.objects.filter(rarity="common"),
        "rare_stickers": Sticker.objects.filter(rarity="rare"),
        "epic_stickers": Sticker.objects.filter(rarity="epic"),
    }
    return render(request, "guest/stickers.html", context)