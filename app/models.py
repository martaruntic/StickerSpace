"""
    Author: Mihajlo Sićović (2023/0029), Sofija Jovanović (2023/0018)

    All model tables derived from the Django Model class.
"""

from django.conf import settings
from django.db import models

# Create your models here.


class BlockList(models.Model):
    """
        Contains data about blocked users. When an administrator blocks a user,
        their account is deleted, and the email is stored in this table to prevent
        re-registration with the same data.
    """
    idblock_list = models.AutoField(db_column='idBLOCK_LIST', primary_key=True)  # Field name made lowercase.
    username = models.CharField(max_length=45)
    email = models.CharField(unique=True, max_length=45)

    class Meta:
        managed = True
        db_table = 'block_list'


class Collection(models.Model):
    """
        Contains data about sticker collections that group stickers by theme or type.
        The administrator can create and manage collections, as well as determine
        whether a collection is active and available to be won in the game.
    """
    idcollection = models.AutoField(db_column='idCOLLECTION', primary_key=True)  # Field name made lowercase.
    name = models.CharField(unique=True, max_length=45)
    active = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'collection'


class Sticker(models.Model):
    """
        Contains data about stickers that can be won by playing the game or traded
        between users. Each sticker belongs to a specific collection and has a defined
        rarity (common, rare, epic), which depends on the game's difficulty and the
        achieved score.
    """
    idsticker = models.AutoField(db_column='idSTICKER', primary_key=True)  # Field name made lowercase.
    name = models.CharField(max_length=50)
    rarity = models.CharField(max_length=20)
    src = models.CharField(max_length=100)
    collection = models.ForeignKey(Collection, models.CASCADE, db_column='collection')

    class Meta:
        managed = True
        db_table = 'sticker'


class HasSticker(models.Model):
    """
        Represents the relationship between a user and the stickers they own. This table
        enables tracking of each user's collection, including the number of copies of a
        given sticker, which is important for trading stickers between users.
    """
    iduser = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, db_column='idUSER')  # Field name made lowercase.
    idsticker = models.ForeignKey('Sticker', models.CASCADE,
                                  db_column='idSTICKER')  # Field name made lowercase.
    quantity = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'has_sticker'


class Trade(models.Model):
    """
        Contains data about sticker trade requests between users.
        One user can send a request to another user by choosing one of their own and one
        of the other user's stickers. The trade is only completed once the other user
        accepts the request.
    """
    idtrade = models.AutoField(db_column='idTRADE', primary_key=True)  # Field name made lowercase.
    user_sender = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, db_column='user_sender')
    user_receiver = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, db_column='user_receiver', related_name='trade_user_receiver_set')
    sticker_sender = models.ForeignKey(Sticker, models.CASCADE, db_column='sticker_sender')
    sticker_receiver = models.ForeignKey(Sticker, models.CASCADE, db_column='sticker_receiver', related_name='trade_sticker_receiver_set')
    created_at = models.DateTimeField()

    class Meta:
        managed = True
        db_table = 'trade'


class Leaderboard(models.Model):
    """
        Contains data about users' scores in the game, used to display the leaderboard.
        The leaderboard allows comparison of results between users and can be filtered
        by time period and game difficulty.
    """
    idleaderboard = models.AutoField(db_column='idLEADERBOARD', primary_key=True)  # Field name made lowercase.
    score = models.IntegerField()
    finished_at = models.DateTimeField()
    iduser = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, db_column='idUSER')  # Field name made lowercase.
    difficulty = models.CharField(max_length=20)

    class Meta:
        managed = True
        db_table = 'leaderboard'
