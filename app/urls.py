"""
URL configuration for stickerspace project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path
from app.views.auth_views import *
from app.views.guest_views import *
from app.views.user_views import *
from app.views.admin_views import *

"""
   Django URL configuration

   Author: Sofija Jovanović (2023/0018)

   Date: 15.06.2026.

   Description: Creation and wiring of URL routes for the StickerSpace application.
"""
urlpatterns = [
   path('', show_index, name='index'),
   path('login/', show_index, name='index-login'),
   path("guest/dashboard/", show_guest_dashboard, name="guest_dashboard"),
   path('dashboard/', show_dashboard, name='dashboard'),
   path("leaderboard/", show_leaderboard, name="leaderboard"),
   path("profile/", show_profile, name="profile"),
   path('trade/create/', create_trade, name='create_trade'),
   path("register/", show_register, name="register"),
   path("profiles/", show_search_profiles, name="search_profiles"),
   path('trade/new/<int:target_user_id>/<int:sticker_id>/', select_my_sticker, name='select_my_sticker'),
   path("stickers/", show_stickers, name="stickers"),
   path("trade-my-sticker/", show_trade_my_sticker, name="trade_my_sticker"),
   path("trading/", show_trading, name="trading"),
   path("guest/leaderboard/", show_guest_leaderboard, name="guest_leaderboard"),
   path("guest/stickers/", show_guest_stickers, name="guest_stickers"),
   path("app-admin/users/", show_admin_users, name="admin_users"),
   path("app-admin/users/<int:user_id>/block/", block_user, name="block_user"),
   path("app-admin/collections/", show_admin_collections, name="admin_collections"),
   path("app-admin/new-sticker/", show_admin_new_sticker, name="admin_new_sticker"),
   path("logout/", show_logout, name="logout"),
   path("api/stickers", stickers_data, name="stickers_data"),
   path('api/search-profiles/', search_profiles, name='search_profiles_api'),
   path('api/game-over/', game_over, name='game_over'),
   path('respond_to_trade/<int:trade_id>/', respond_to_trade, name='respond_to_trade'),
   path('api/sound-urls/', get_sound_urls, name='sound_urls'),
]
