"""
    Author: Mihajlo Sićović (2023/0029), Dušica Tasić (2023/0429), Marta Runtić (2023/0489), Sofija Jovanović (2023/0018)

    This module contains Django view functions for the logged-in user.
    All functions are protected and available exclusively to logged-in users.
"""

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import F

from django.shortcuts import render, get_object_or_404, redirect

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from django.views.decorators.http import require_POST

from app.models import Leaderboard, Sticker, HasSticker, Trade
from app.views.game_views import game


import requests
from django.http import JsonResponse
from django.conf import settings


@login_required
def show_dashboard(request):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        Shows the game to the logged-in user.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`dashboard.html`
    """
    return render(request, "dashboard.html")


@login_required
def show_leaderboard(request):
    """
        Author: Sofija Jovanović (2023/0018)
        Changes: Dušica Tasić (2023/0429)

        **Description:**

        Displays the table of game results.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`leaderboard.html`
    """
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
    return render(request, "leaderboard.html", context)


@login_required
def show_profile(request):
    """
        Author: Dušica Tasić (2023/0429)

        **Description:**

        Renders the selected user's page and displays their
        stickers. It is possible to press the Trade button to start the process
        of trading stickers.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`profile.html`
    """
    username = request.GET.get('user')
    profile_user = get_object_or_404(User, username=username)

    context = {
        'profile_user': profile_user,
        'grouped_stickers': get_grouped_stickers(profile_user),
    }
    return render(request, 'profile.html', context)


@login_required
def select_my_sticker(request, target_user_id, sticker_id):
    """
        Author: Dušica Tasić (2023/0429)

        **Description:**

        From their own sticker collection, the user chooses one to
        trade with another user. If the trade is successful, the
        user will lose the chosen sticker from their collection.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`tradeMySticker.html`
    """
    target_user = get_object_or_404(User, id=target_user_id)
    target_sticker = get_object_or_404(Sticker, idsticker=sticker_id)

    target_owns = HasSticker.objects.filter(
        iduser=target_user, idsticker=target_sticker, quantity__gt=0
    ).exists()

    if not target_owns:
        messages.error(request, "This user does not have that sticker anymore.")
        target_user = User.objects.get(id=target_user_id)
        return redirect(reverse('profile') + f"?user={target_user.username}")

    context = {
        'target_user': target_user,
        'target_sticker': target_sticker,
        'target_sticker_image': f'stickers/{target_sticker.collection.name}/{target_sticker.src}',
        'grouped_stickers': get_grouped_stickers(request.user),
    }
    return render(request, 'tradeMySticker.html', context)


@login_required
def create_trade(request):
    """
        Author: Dušica Tasić (2023/0429)

        **Description:**

        Creates a sticker trade request and sends it to the chosen
        user. A user cannot request a sticker that the other user
        does not own.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`tradeMySticker.html`
    """
    if request.method != "POST":
        return redirect('search_profiles')

    target_user = get_object_or_404(User, id=request.POST.get("target_user_id"))
    target_sticker = get_object_or_404(Sticker, idsticker=request.POST.get("target_sticker_id"))
    my_sticker = get_object_or_404(Sticker, idsticker=request.POST.get("my_sticker_id"))

    i_own = HasSticker.objects.filter(
        iduser=request.user, idsticker=my_sticker, quantity__gt=0
    ).exists()
    they_own = HasSticker.objects.filter(
        iduser=target_user, idsticker=target_sticker, quantity__gt=0
    ).exists()

    if not i_own or not they_own:
        messages.error(request, "Trade is not possible.")
        return redirect(reverse('profile') + f"?user={target_user.username}")

    Trade.objects.create(
        user_sender=request.user,
        user_receiver=target_user,
        sticker_sender=my_sticker,
        sticker_receiver=target_sticker,
        created_at=timezone.now(),
    )

    messages.success(request, "Trade sent!")
    return redirect('search_profiles')


@login_required
def show_search_profiles(request):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        Displays the profile search page.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`searchProfiles.html`
    """
    return render(request, "searchProfiles.html")


def get_grouped_stickers(user):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        Helper function that, for a given user account, fetches all
        stickers from the database, checks the quantity the user owns and
        groups them by rarity (common, rare, epic).

        :returns: A list of stickers grouped by rarity
    """
    rarity_config = [
        ('common', 'white'),
        ('rare', 'royalblue'),
        ('epic', 'rebeccapurple'),
    ]

    owned = HasSticker.objects.filter(iduser=user).values_list('idsticker_id', 'quantity')
    owned_map = dict(owned)

    all_stickers = (
        Sticker.objects
        .select_related('collection')
        .order_by('rarity', 'name')
    )

    grouped = {rarity: [] for rarity, _ in rarity_config}

    for sticker in all_stickers:
        quantity = owned_map.get(sticker.idsticker, 0)
        grouped.setdefault(sticker.rarity, []).append({
            'idsticker': sticker.idsticker,
            'name': sticker.name,
            'collection': sticker.collection.name,
            'quantity': quantity,
            'owned': quantity > 0,
            'image_url': f'stickers/{sticker.collection.name}/{sticker.src}',
        })

    return [
        {'rarity': rarity, 'color': color, 'items': grouped.get(rarity, [])}
        for rarity, color in rarity_config
    ]


@login_required
def show_stickers(request):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        Renders the page with the logged-in user's sticker collection.
        Ownership and quantity data is fetched via the shared function
        get_grouped_stickers, which is also used by the AJAX refresh endpoint.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`stickers.html`
    """
    context = {'grouped_stickers': get_grouped_stickers(request.user)}
    return render(request, 'stickers.html', context)


@login_required
def stickers_data(request):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        Returns the current state of the logged-in user's sticker collection
        in JSON format. Used for AJAX refreshing of the page every 5
        seconds, without needing to reload the whole page.

        Access is allowed only to logged-in users.

        :returns: A JSON representation of the list of stickers grouped by rarity
    """
    return JsonResponse({'grouped_stickers': get_grouped_stickers(request.user)})


@login_required
def show_trade_my_sticker(request):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        Renders the page for trading a sticker with another user.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`tradeMySticker.html`
    """
    return render(request, "tradeMySticker.html")


@login_required
def show_trading(request):
    """
        Author: Dušica Tasić (2023/0429)

        **Description:**

        Renders the page that displays all active sticker trade
        requests. The user can choose to accept or reject a
        trade.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`trading.html`
    """
    trades = Trade.objects.filter(user_receiver=request.user).select_related(
        'user_sender', 'sticker_sender', 'sticker_receiver'
    )

    trade_data = []
    for trade in trades:
        trade_data.append({
            "trade": trade,
            "give_img": f"stickers/{trade.sticker_receiver.collection.name}/{trade.sticker_receiver.src}",
            "receive_img": f"stickers/{trade.sticker_sender.collection.name}/{trade.sticker_sender.src}",
        })

    return render(request, "trading.html", {"trade_data": trade_data})


@login_required
def respond_to_trade(request, trade_id):
    """
        Author: Dušica Tasić (2023/0429)

        **Description:**

        Depending on the option the user chose, displays the
        corresponding message and deletes the trade request from the database. It
        again checks whether both users still have the sticker they are giving to
        the other. If the user confirmed the trade, the system swaps the
        offered stickers.

        Access is allowed only to logged-in users.

        **Template:**

        :template:`trading.html`
    """
    trade = get_object_or_404(Trade, idtrade=trade_id, user_receiver=request.user)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "reject":
            trade.delete()

        elif action == "accept":
            sender_has = HasSticker.objects.filter(
                iduser=trade.user_sender, idsticker=trade.sticker_sender, quantity__gt=0
            ).exists()

            if not sender_has:
                trade.delete()
                messages.error(request, "This trade is no longer available.")
                return redirect("trading")

            receiver_has = HasSticker.objects.filter(
                iduser=trade.user_receiver, idsticker=trade.sticker_receiver, quantity__gt=0
            ).exists()

            if not receiver_has:
                trade.delete()
                messages.error(request, "You don't have the offered sticker anymore.")
                return redirect("trading")

            # sender loses their sticker
            HasSticker.objects.filter(
                iduser=trade.user_sender, idsticker=trade.sticker_sender
            ).update(quantity=F('quantity') - 1)

            # sender gains the receiver's sticker
            updated = HasSticker.objects.filter(
                iduser=trade.user_sender, idsticker=trade.sticker_receiver
            ).update(quantity=F('quantity') + 1)
            if not updated:
                HasSticker.objects.create(
                    iduser=trade.user_sender, idsticker=trade.sticker_receiver, quantity=1
                )

            # receiver (you) loses their sticker
            HasSticker.objects.filter(
                iduser=trade.user_receiver, idsticker=trade.sticker_receiver
            ).update(quantity=F('quantity') - 1)

            # receiver gains the sender's sticker
            updated = HasSticker.objects.filter(
                iduser=trade.user_receiver, idsticker=trade.sticker_sender
            ).update(quantity=F('quantity') + 1)
            if not updated:
                HasSticker.objects.create(
                    iduser=trade.user_receiver, idsticker=trade.sticker_sender, quantity=1
                )

            trade.delete()
            messages.success(request, "Trade accepted!")

    return redirect("trading")


@login_required
@require_POST
def game_over(request):
    """
        Author: Marta Runtić (2023/0489)

        **Description:**

        Handles the end of the game for a logged-in user. Forwards the
        request to the game function, which records the achieved result on the
        leaderboard and awards the corresponding sticker to the user based on
        the achieved result.

        Access is allowed only to logged-in users.

        :returns: JSON representation of the state at the end of the game
    """
    return game(request)


@login_required
def search_profiles(request):
    """
        Author: Marta Runtić (2023/0489)

        **Description:**

        Searches users by part of their username and returns
        the results in JSON format. The currently logged-in user and
        administrator accounts are excluded from the search results.

        Access is allowed only to logged-in users.

        :returns: JSON representation of the search results
    """
    query = request.GET.get('q', '').strip()
    users = []

    if query:
        User = get_user_model()
        matched = (
            User.objects
            .filter(username__icontains=query)
            .exclude(id=request.user.id)   # don't show yourself
            .exclude(is_staff=True)         # don't show the admin
            .values('username')
            [:200]                           # max 200 results
        )
        users = list(matched)

    return JsonResponse({'users': users})


SOUND_IDS = {

    'shoot':     421704,
    'hit':       506587,
    'lifeLost':  391655,
    'gameOver':  475347,
    'waveClear': 397354,
    'win':       843046,
    'sticker':   341695,
}

_SOUND_URLS = {}


def _load_sound_urls():
    """
        Author: Marta Runtić (2023/0489)

        **Description:**

        Helper function that, when the application starts, fetches
        preview URL addresses of sound effects from the Freesound service and
        caches them in local memory for faster access during gameplay.
    """
    global _SOUND_URLS
    if _SOUND_URLS:
        return
    api_key = settings.FREESOUND_API_KEY
    for key, sound_id in SOUND_IDS.items():
        try:
            r = requests.get(
                f"https://freesound.org/apiv2/sounds/{sound_id}/",
                params={'token': api_key},
                timeout=10
            )
            if r.status_code == 200:
                previews = r.json().get('previews', {})
                url = previews.get('preview-hq-mp3') or previews.get('preview-lq-mp3')
                if url:
                    _SOUND_URLS[key] = url
        except requests.RequestException:
            pass

_load_sound_urls()  # called once when the module is loaded


def get_sound_urls(request):
    """
        Author: Marta Runtić (2023/0489)

        **Description:**

        Returns the previously loaded sound effect URL addresses in JSON
        format. The frontend uses this data to play sounds during the
        game without direct access to the Freesound API key.

        Access is allowed to all users.

        :returns: A JSON representation of the sound effects
    """
    return JsonResponse({'urls': _SOUND_URLS})
