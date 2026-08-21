"""
    Author: Mihajlo Sićović (2023/0029)

    This module contains Django view functions for user administration.
    All functions are protected and available exclusively to logged-in admins.
"""

import os
import re
from collections import defaultdict

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST

from app.models import BlockList, Collection, Sticker


@login_required
def show_admin_collections(request):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        GET: Displays the page for managing collections and stickers.
        Stickers are grouped by rarity (common, rare, epic).
        The data is passed to the template for display.

        POST: Deactivates all collections.
        Activates only the collections marked with checkboxes.
        After processing, redirects the user back to the same page.

        Access is allowed only to admins.

        **Template:**

        :template:`admin/collections.html`
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden("Forbidden")

    if request.method == "POST":
        Collection.objects.update(active=0)

        selected = request.POST.getlist("active_collections")

        Collection.objects.filter(
            idcollection__in=selected
        ).update(active=1)

        return redirect("admin_collections")

    collections = Collection.objects.all().order_by("name")

    collection_data = []

    for collection in collections:
        stickers = Sticker.objects.filter(collection=collection)

        grouped = defaultdict(list)

        for sticker in stickers:
            rarity = sticker.rarity.lower()  # normalize
            grouped[rarity].append(sticker)

        collection_data.append({
            "collection": collection,
            "stickers": grouped
        })

    return render(request, "admin/collections.html", {
        "collections": collection_data
    })


@login_required
def show_admin_new_sticker(request):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        GET: Displays the page for adding a new sticker.
        Passes the list of existing collections to the template.

        POST: Creates a new sticker in the database.
        If the collection does not exist, creates it and makes the corresponding folder.
        Saves the image to the ../static/stickers/<collection>/ folder.
        After a successful save, redirects the user back to the collections page.

        Access is allowed only to admins.

        **Template:**

        :template:`admin/new-sticker.html`
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden("Forbidden")

    collections = Collection.objects.order_by("name")

    if request.method == "GET":
        return render(request, "admin/new-sticker.html", {"collections": collections})

    # ── POST ──────────────────────────────────────────────────────────────────
    name = request.POST.get("name", "").strip()
    rarity = request.POST.get("rarity", "").strip()
    collection_name = request.POST.get("collection", "").strip()
    image = request.FILES.get("image")

    def error(msg):
        return render(request, "admin/new-sticker.html", {
            "collections": collections,
            "error": msg
        })

    if not name or not collection_name or rarity not in ("common", "rare", "epic"):
        return error("All fields are required.")

    if len(name) > 50:
        return error("Sticker name is too long.")

    if re.search(r'[<>:"/\\|?*\x00-\x1f]', collection_name) or collection_name.endswith('.'):
        return error("Collection name contains invalid characters.")

    if len(collection_name) > 45:
        return error("Collection name is too long.")

    if len(image.name) > 100:
        return error("Image name is too long.")

    ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}

    ext = os.path.splitext(image.name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return error(f"Image must be one of: {', '.join(ALLOWED_EXTENSIONS)}")

    # ── Resolve / create collection ───────────────────────────────────────────
    collection, _ = Collection.objects.get_or_create(
        name=collection_name,
        defaults={"active": 1},
    )

    if Sticker.objects.filter(name=name, collection=collection).exists():
        return error(f'A sticker named "{name}" already exists in "{collection.name}".')

    # ── Ensure the folder exists ──────────────────────────────────────────────
    stickers_root = os.path.join(settings.BASE_DIR, "static", "stickers")
    collection_dir = os.path.join(stickers_root, collection.name)
    os.makedirs(collection_dir, exist_ok=True)

    # ── Guard against duplicate filename ─────────────────────────────────────
    original_filename = os.path.basename(image.name)
    destination = os.path.join(collection_dir, original_filename)

    if os.path.exists(destination):
        return error(
            f'A file named "{original_filename}" already exists '
            f'in collection "{collection.name}". Rename your file and try again.'
        )

    # ── Save image to disk ────────────────────────────────────────────────────
    with open(destination, "wb+") as fh:
        for chunk in image.chunks():
            fh.write(chunk)

    # ── Create the sticker record ─────────────────────────────────────────────
    Sticker.objects.create(
        name=name,
        rarity=rarity,
        src=f"{original_filename}",
        collection=collection,
    )

    return redirect("admin_collections")


@login_required
def show_admin_users(request):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        Displays the page for managing users. Retrieves all
        active users (who are not superusers) and blocked users
        from the block list, and passes them to the HTML template for display.

        Access is allowed only to admins.

        **Template:**

        :template:`admin/users.html`
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden("Forbidden")

    active_users = User.objects.exclude(is_superuser=True).order_by("username")
    blocked_users = BlockList.objects.all().order_by("username")

    return render(request, "admin/users.html", {
        "active_users": active_users,
        "blocked_users": blocked_users,
    })


@login_required
@require_POST
def block_user(request, user_id):
    """
        Author: Mihajlo Sićović (2023/0029)

        **Description:**

        Handles the request to block a user. Finds the user
        by ID, adds them to the block list and deletes them from the users table.
        The action is not performed if the user is an admin or if the user
        is trying to block themselves.

        Access is allowed only to admins.

        **Template:**

        :template:`admin/users.html`
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden("Forbidden")

    user = get_object_or_404(User, id=user_id)

    if user != request.user and not user.is_superuser:
        BlockList.objects.get_or_create(
            email=user.email,
            defaults={"username": user.username},
        )
        user.delete()

    return redirect("admin_users")
