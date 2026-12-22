TRANSLATIONS = {
    "en": {
        "Home": "Home", "Explore": "Explore", "New post": "New post",
        "Messages": "Messages", "Notifications": "Notifications",
        "My profile": "My profile", "Log out": "Log out",
        "Search users…": "Search users…", "Log in": "Log in",
        "Sign up": "Sign up", "Username or email": "Username or email",
        "Password": "Password", "Remember me": "Remember me",
        "Don't have an account?": "Don't have an account?",
        "Already have an account?": "Already have an account?",
        "Create an account to share your world in photos": "Create an account to share your world in photos",
        "Log in to your account": "Log in to your account",
        "Message…": "Message…", "Send": "Send", "New message": "New message",
        "Search": "Search", "Choose a photo or video": "Choose a photo or video",
        "Write a caption…": "Write a caption…", "Publish post": "Publish post",
        "Language": "Language",
    },
    "fa": {
        "Home": "خانه", "Explore": "کاوش", "New post": "پست جدید",
        "Messages": "پیام‌ها", "Notifications": "اعلان‌ها",
        "My profile": "پروفایل من", "Log out": "خروج",
        "Search users…": "جستجوی کاربران…", "Log in": "ورود",
        "Sign up": "ثبت‌نام", "Username or email": "نام کاربری یا ایمیل",
        "Password": "رمز عبور", "Remember me": "مرا به خاطر بسپار",
        "Don't have an account?": "حساب کاربری نداری؟",
        "Already have an account?": "قبلاً حساب کاربری ساخته‌ای؟",
        "Create an account to share your world in photos": "حساب بساز و دنیایت را با عکس‌ها به اشتراک بگذار",
        "Log in to your account": "وارد حساب کاربری‌ات شو",
        "Message…": "پیام…", "Send": "ارسال", "New message": "پیام جدید",
        "Search": "جستجو", "Choose a photo or video": "یک عکس یا ویدئو انتخاب کن",
        "Write a caption…": "توضیحی بنویس…", "Publish post": "انتشار پست",
        "Language": "زبان",
    },
    "de": {
        "Home": "Startseite", "Explore": "Entdecken", "New post": "Neuer Beitrag",
        "Messages": "Nachrichten", "Notifications": "Benachrichtigungen",
        "My profile": "Mein Profil", "Log out": "Abmelden",
        "Search users…": "Nutzer suchen…", "Log in": "Anmelden",
        "Sign up": "Registrieren", "Username or email": "Benutzername oder E-Mail",
        "Password": "Passwort", "Remember me": "Angemeldet bleiben",
        "Don't have an account?": "Noch kein Konto?",
        "Already have an account?": "Du hast bereits ein Konto?",
        "Create an account to share your world in photos": "Erstelle ein Konto und teile deine Welt in Fotos",
        "Log in to your account": "Melde dich bei deinem Konto an",
        "Message…": "Nachricht…", "Send": "Senden", "New message": "Neue Nachricht",
        "Search": "Suchen", "Choose a photo or video": "Foto oder Video auswählen",
        "Write a caption…": "Bildunterschrift schreiben…", "Publish post": "Beitrag veröffentlichen",
        "Language": "Sprache",
    },
}

LANGUAGES = {"en": "English", "fa": "فارسی", "de": "Deutsch"}


def translate(language, message):
    return TRANSLATIONS.get(language, TRANSLATIONS["en"]).get(
        message, TRANSLATIONS["en"].get(message, message)
    )
