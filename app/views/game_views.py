"""
    Author: Marta Runtić (2023/0489), Dušica Tasić (2023/0429)

    Module that determines the stickers a user wins upon finishing the game.
"""

import json
import random
from datetime import datetime, timezone
from app.models import Leaderboard, Sticker, Collection
from django.http import JsonResponse


RARITY_MAP = {
    'EASY':   'common',
    'NORMAL': 'rare',
    'HARD':   'epic',
}

RARITY_FALLBACK = {
    'epic': 'rare',
    'rare': 'common',
    'common': None,
}


RARITY_THRESHOLD = {
    'EASY': 10000,
    'NORMAL': 25000,
    'HARD': 50000
}


def game(request):
    """
        Author: Marta Runtić (2023/0489)

        **Description:**

        Handles the end of the game for a logged-in user. Based on
        the submitted score and game difficulty, records the achieved
        score on the leaderboard, determines the rarity of the sticker the
        user wins, and awards the corresponding sticker from the active
        collections. Returns the achieved score, the game difficulty and
        information about the won sticker in JSON format.

        Access is allowed only to logged-in users.

        :returns: JSON representation of the state at the end of the game
    """

    try:
        data       = json.loads(request.body)
        score      = int(data.get('score', 0))
        difficulty = data.get('difficulty', 'EASY').upper()
        won        = bool(data.get('won', False))
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({'error': 'Invalid data'}, status=400)

    if difficulty not in RARITY_MAP:
        difficulty = 'EASY'

    awarded_sticker = None

    # 1. Save the score to the leaderboard
    if won:
        Leaderboard.objects.create(
            score=score,
            finished_at=datetime.now(tz=timezone.utc),
            iduser=request.user,
            difficulty=difficulty.lower(),
        )

        # 2. Determine the sticker's rarity
        rarity = RARITY_MAP[difficulty]

        if score < RARITY_THRESHOLD[difficulty]:
            rarity = RARITY_FALLBACK.get(rarity)

        if rarity is not None:
            # Take stickers of the appropriate rarity from active collections
            active_collections = Collection.objects.filter(active=1)
            candidates = Sticker.objects.filter(
                rarity=rarity,
                collection__in=active_collections
            )

            if candidates.exists():
                sticker = random.choice(list(candidates))

                # Add the sticker to the user (or increase the quantity)
                from django.db import connection

                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT quantity FROM has_sticker WHERE idUSER = %s AND idSTICKER = %s",
                        [request.user.id, sticker.idsticker]
                    )
                    row = cursor.fetchone()
                    if row:
                        cursor.execute(
                            "UPDATE has_sticker SET quantity = %s WHERE idUSER = %s AND idSTICKER = %s",
                            [row[0] + 1, request.user.id, sticker.idsticker]
                        )
                    else:
                        cursor.execute(
                            "INSERT INTO has_sticker (idUSER, idSTICKER, quantity) VALUES (%s, %s, %s)",
                            [request.user.id, sticker.idsticker, 1]
                        )
                awarded_sticker = {
                    'name':       sticker.name,
                    'rarity':     sticker.rarity,
                    'collection': sticker.collection.name,
                    'src':        sticker.src,
                }

    return JsonResponse({
        'score':      score,
        'difficulty': difficulty,
        'sticker':    awarded_sticker,
    })