"""
    Author: Sofija Jovanović (2023/0018)

    This module contains Django view functions for user authentication.

    Covers:
    - user login;
    - user logout;
    - registration of new users;
    - validation of username, email address and password;
    - redirecting users to the appropriate pages
      depending on their role.
"""

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password

from app.models import BlockList


def show_index(request):
    """
           Author: Sofija Jovanović (2023/0018)

           **Description:**

           GET: Displays the home page with the user login form.

           If the user is already logged in, redirects them to the appropriate
           page:
           - an administrator to the user management page;
           - a regular user to the user dashboard.

           POST: Processes the data entered into the login form.

           Checks:
           - whether the username and password were entered;
           - whether a user with the given username exists;
           - whether the entered password is correct.

           After a successful login, the administrator is redirected to the
           user management page, while a regular user is redirected
           to the user dashboard.

           In case of a failed login, the home page is displayed again
           with the appropriate error message.

           **Template:**

           :template:`index.html`
       """
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect("admin_users")
        else:
            return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        if not username or not password:
            return render(request, "index.html", {
                "error": "All fields are required"
            })

        if not User.objects.filter(username=username).exists():
            return render(request, "index.html", {
                "error": "User with this username does not exist"
            })

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            if user.is_superuser:
                return redirect("admin_users")
            else:
                return redirect("dashboard")

        return render(request, "index.html", {
            "error": "Incorrect password"
        })

    return render(request, "index.html")

def show_logout(request):
    """
        Author: Sofija Jovanović (2023/0018)

        **Description:**

        Logs the currently logged-in user out of the system.

        After logging out, the user is redirected to the home page
        with the login form.
    """
    logout(request)
    return redirect("index")

def show_register(request):
    """
            Author: Sofija Jovanović (2023/0018)

            **Description:**

            GET: Displays the page with the registration form for a new user.

            If the user is already logged in, redirects them to the appropriate
            page:
            - an administrator to the user management page;
            - a regular user to the user dashboard.

            POST: Processes the data entered into the registration form.

            Checks:
            - whether all required fields are filled in;
            - whether the email address is in a valid format;
            - whether the password and its confirmation match;
            - whether the password satisfies Django's validation rules;
            - whether the username already exists;
            - whether the email address already belongs to an existing user;
            - whether the email address is on the list of blocked users.

            A temporary User object is created for password validation, so
            that it is possible to check the similarity of the password to the
            username and email address.

            After successful validation, a new user is created using the
            Django authentication system and the user is redirected to the
            home page.

            In case of an error, the registration form is displayed again
            with the appropriate message.

            **Template:**

            :template:`register.html`
        """
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect("admin_users")
        else:
            return redirect("dashboard")
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        confirmpass = request.POST.get("confirmpass")

        if not username or not email or not password or not confirmpass:
            return render(request, "register.html", {
                "error": "All fields are required"
            })

        try:
            validate_email(email)
        except ValidationError:
            return render(request, "register.html", {
                "error": "Invalid email format"
            })

        if password != confirmpass:
            return render(request, "register.html", {
                "error": "Passwords do not match"
            })

        temporary_user = User(
            username=username,
            email=email
        )

        try:
            validate_password(
                password,
                user=temporary_user
            )
        except ValidationError as e:
            return render(request, "register.html", {
                "error": e.messages[0]
            })

        if User.objects.filter(username=username).exists():
            return render(request, "register.html", {
                "error": "Username already exists"
            })

        if User.objects.filter(email=email).exists():
            return render(request, "register.html", {
                "error": "Email already exists"
            })

        if BlockList.objects.filter(email=email).exists():
            return render(request, "register.html", {
                "error": "This email is blocked"
            })

        User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        return redirect("index")

    return render(request, "register.html")




