"""Texts in every language. To add one, copy a block and translate it."""

LANGUAGES = {"en": "English", "ar": "العربية", "fr": "Français"}
RTL = {"ar"}

ARABIC_NAMES = {"fajr": "الفجر", "dhuhr": "الظهر", "asr": "العصر", "maghrib": "المغرب",
                "isha": "العشاء", "jumuah": "الجمعة"}

# Verses for the lock screen. The meaning is given in plain words, not as a
# formal translation.
VERSES = {
    "fajr": ("أَقِمِ الصَّلَاةَ لِدُلُوكِ الشَّمْسِ إِلَىٰ غَسَقِ اللَّيْلِ وَقُرْآنَ الْفَجْرِ", "17:78"),
    "dhuhr": ("إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَوْقُوتًا", "4:103"),
    "asr": ("حَافِظُوا عَلَى الصَّلَوَاتِ وَالصَّلَاةِ الْوُسْطَىٰ وَقُومُوا لِلَّهِ قَانِتِينَ", "2:238"),
    "maghrib": ("وَأَقِمِ الصَّلَاةَ لِذِكْرِي", "20:14"),
    "isha": ("وَاسْتَعِينُوا بِالصَّبْرِ وَالصَّلَاةِ", "2:45"),
}

TEXT = {
    "en": {
        "theme": "Theme", "theme_auto": "Same as Windows", "theme_light": "Light", "theme_dark": "Dark",
        "to_dark": "Dark theme", "to_light": "Light theme",
        "animations": "Animations", "animations_hint": "The moving sky, stars and page effects.",
        "fajr": "Fajr", "dhuhr": "Dhuhr", "asr": "Asr", "maghrib": "Maghrib", "isha": "Isha",
        "jumuah": "Jumu'ah",
        "nav_today": "Today", "nav_prayers": "Prayers", "nav_location": "Location",
        "nav_strict": "Strict mode", "nav_settings": "Settings",
        "next_lock": "Next lock: {prayer}", "in_time": "in {time}", "h": "h", "min": "min",
        "locks": "Locks {start} to {end}", "no_lock": "No lock", "tomorrow": "tomorrow",
        "nothing": "No locks are on", "nothing_hint": "Switch on a prayer below.",
        "set_city": "Choose your city", "set_city_hint": "Prayer times are worked out for the place you live.",
        "week": "Last 7 days", "week_empty": "Your prayer locks will show here.",
        "week_line": "{kept} locks kept, {left} left early",
        "prayers_hint": "Choose when each lock starts and how long it stays.",
        "col_after": "Starts after adhan", "col_length": "Length", "col_fix": "Correct the time",
        "fix_hint": "Use \"Correct the time\" if your mosque's timetable is a few minutes different.",
        "friday": "Friday Dhuhr (Jumu'ah) length",
        "search_city": "Search for your city", "no_city": "No city found. Try another spelling, or a bigger town nearby.",
        "current_city": "Prayer times for {city}",
        "method": "Calculation method",
        "strict_title_off": "Lock the settings too",
        "strict_text": "In strict mode you can't switch a lock off, change the times, or quit the app until the time you choose is over. You can make it longer, but not shorter.",
        "strict_on": "Strict mode is on", "strict_until": "Until {date}",
        "strict_days": "{n} days", "strict_day": "1 day", "strict_start": "Start strict mode",
        "strict_extend": "Make it longer",
        "strict_confirm": "Start strict mode until {date}? You can't undo this.",
        "strict_yes": "Yes, start", "cancel": "Cancel",
        "strict_note_exit": "The emergency exit is on, so you can still leave a lock by typing a sentence.",
        "strict_note_noexit": "The emergency exit is off, so you can't leave a lock until its time is over. You can still shut down the PC.",
        "strict_blocked": "Strict mode is on until {date}, so this can't be changed.",
        "strict_need_city": "Choose your city first, so the locks are at the right times.",
        "language": "Language", "lock_type": "Also use the Windows lock screen",
        "lock_type_hint": "Stricter: Windows itself is locked during the prayer too, and locks again if you sign in.",
        "warn": "Tell me before a lock", "warn_hint": "Time to save your work.",
        "exit": "Emergency exit", "exit_hint": "Lets you leave a lock by typing a sentence.",
        "auto": "Start with Windows", "auto_hint": "Without this, nothing is locked until you open the app.",
        "test": "Try the lock screen", "test_hint": "Locks the PC for 20 seconds.", "test_btn": "Try it",
        "warn_title": "{prayer} lock in {n} min", "warn_text": "Save your work and get ready for prayer.",
        "tray_open": "Open IqamaLock", "tray_quit": "Quit", "tray_strict": "Strict mode is on",
        "tray_running": "IqamaLock is still running", "tray_running_text": "You can find it next to the clock.",
        "opens_at": "Your PC opens at {time}", "time_to_pray": "Time to pray",
        "emergency": "Emergency", "em_title": "Is it a real emergency?",
        "em_text": "Type this sentence to open your PC:",
        "em_sentence": "I have an emergency and I will pray as soon as I can",
        "em_open": "Open my PC", "em_back": "Go back",
        "m_fajr": "Keep up the prayer from noon until the dark of night, and the recitation at dawn.",
        "m_dhuhr": "Prayer is a duty for the believers at set times.",
        "m_asr": "Guard the prayers, and the middle prayer, and stand devoted before God.",
        "m_maghrib": "Keep up the prayer to remember Me.",
        "m_isha": "Seek help in patience and prayer.",
        "quran": "Quran {ref}",
    },
    "ar": {
        "theme": "المظهر", "theme_auto": "مثل ويندوز", "theme_light": "فاتح", "theme_dark": "داكن",
        "to_dark": "المظهر الداكن", "to_light": "المظهر الفاتح",
        "animations": "الحركة", "animations_hint": "السماء المتحركة والنجوم وتأثيرات الصفحات.",
        "fajr": "الفجر", "dhuhr": "الظهر", "asr": "العصر", "maghrib": "المغرب", "isha": "العشاء",
        "jumuah": "الجمعة",
        "nav_today": "اليوم", "nav_prayers": "الصلوات", "nav_location": "الموقع",
        "nav_strict": "الوضع الصارم", "nav_settings": "الإعدادات",
        "next_lock": "القفل القادم: {prayer}", "in_time": "بعد {time}", "h": "س", "min": "د",
        "locks": "القفل من {start} إلى {end}", "no_lock": "بلا قفل", "tomorrow": "غدًا",
        "nothing": "لا يوجد قفل مفعّل", "nothing_hint": "فعّل صلاة من القائمة أدناه.",
        "set_city": "اختر مدينتك", "set_city_hint": "تُحسب أوقات الصلاة حسب المكان الذي تعيش فيه.",
        "week": "آخر 7 أيام", "week_empty": "ستظهر هنا أقفال الصلاة.",
        "week_line": "الأقفال المكتملة: {kept}، والمتروكة مبكرًا: {left}",
        "prayers_hint": "اختر متى يبدأ كل قفل وكم يدوم.",
        "col_after": "يبدأ بعد الأذان", "col_length": "المدة", "col_fix": "تصحيح الوقت",
        "fix_hint": "استعمل «تصحيح الوقت» إذا كان توقيت مسجدك يختلف ببضع دقائق.",
        "friday": "مدة قفل صلاة الجمعة",
        "search_city": "ابحث عن مدينتك", "no_city": "لم نجد المدينة. جرّب كتابة أخرى أو مدينة أكبر قريبة منك.",
        "current_city": "أوقات الصلاة في {city}",
        "method": "طريقة الحساب",
        "strict_title_off": "اقفل الإعدادات أيضًا",
        "strict_text": "في الوضع الصارم لا يمكنك إيقاف قفل أو تغيير الأوقات أو إغلاق البرنامج حتى تنتهي المدة التي تختارها. يمكنك تمديدها، ولا يمكنك تقصيرها.",
        "strict_on": "الوضع الصارم مفعّل", "strict_until": "حتى {date}",
        "strict_days": "{n} أيام", "strict_day": "يوم واحد", "strict_start": "تفعيل الوضع الصارم",
        "strict_extend": "تمديد المدة",
        "strict_confirm": "تفعيل الوضع الصارم حتى {date}؟ لا يمكن التراجع عن ذلك.",
        "strict_yes": "نعم، فعّله", "cancel": "إلغاء",
        "strict_note_exit": "مخرج الطوارئ مفعّل، فيمكنك الخروج من القفل بكتابة جملة.",
        "strict_note_noexit": "مخرج الطوارئ متوقف، فلا يمكنك الخروج من القفل قبل انتهاء وقته. ويمكنك دائمًا إطفاء الجهاز.",
        "strict_blocked": "الوضع الصارم مفعّل حتى {date}، لذلك لا يمكن تغيير هذا.",
        "strict_need_city": "اختر مدينتك أولًا لتكون الأقفال في أوقاتها الصحيحة.",
        "language": "اللغة", "lock_type": "استعمال شاشة قفل ويندوز أيضًا",
        "lock_type_hint": "أكثر صرامة: يُقفل ويندوز نفسه وقت الصلاة، ويُقفل من جديد إذا سجّلت الدخول.",
        "warn": "التنبيه قبل القفل", "warn_hint": "وقت لحفظ عملك.",
        "exit": "مخرج الطوارئ", "exit_hint": "يسمح لك بالخروج من القفل بكتابة جملة.",
        "auto": "التشغيل مع ويندوز", "auto_hint": "من دونه لن يُقفل شيء حتى تفتح البرنامج.",
        "test": "تجربة شاشة القفل", "test_hint": "يُقفل الجهاز لمدة 20 ثانية.", "test_btn": "جرّب",
        "warn_title": "قفل صلاة {prayer} بعد {n} د", "warn_text": "احفظ عملك واستعد للصلاة.",
        "tray_open": "فتح IqamaLock", "tray_quit": "خروج", "tray_strict": "الوضع الصارم مفعّل",
        "tray_running": "IqamaLock ما زال يعمل", "tray_running_text": "تجده بجانب الساعة.",
        "opens_at": "يُفتح جهازك الساعة {time}", "time_to_pray": "حان وقت الصلاة",
        "emergency": "طوارئ", "em_title": "هل هي حالة طارئة فعلًا؟",
        "em_text": "اكتب هذه الجملة لفتح جهازك:",
        "em_sentence": "عندي حالة طارئة وسأصلي في أقرب وقت",
        "em_open": "افتح جهازي", "em_back": "رجوع",
        "m_fajr": "", "m_dhuhr": "", "m_asr": "", "m_maghrib": "", "m_isha": "",
        "quran": "القرآن الكريم {ref}",
    },
    "fr": {
        "theme": "Thème", "theme_auto": "Comme Windows", "theme_light": "Clair", "theme_dark": "Sombre",
        "to_dark": "Thème sombre", "to_light": "Thème clair",
        "animations": "Animations", "animations_hint": "Le ciel animé, les étoiles et les effets des pages.",
        "fajr": "Fajr", "dhuhr": "Dhuhr", "asr": "Asr", "maghrib": "Maghrib", "isha": "Isha",
        "jumuah": "Joumoua",
        "nav_today": "Aujourd'hui", "nav_prayers": "Prières", "nav_location": "Lieu",
        "nav_strict": "Mode strict", "nav_settings": "Réglages",
        "next_lock": "Prochain blocage : {prayer}", "in_time": "dans {time}", "h": "h", "min": "min",
        "locks": "Bloqué de {start} à {end}", "no_lock": "Pas de blocage", "tomorrow": "demain",
        "nothing": "Aucun blocage activé", "nothing_hint": "Activez une prière ci-dessous.",
        "set_city": "Choisissez votre ville", "set_city_hint": "Les horaires sont calculés pour l'endroit où vous vivez.",
        "week": "7 derniers jours", "week_empty": "Vos blocages de prière s'afficheront ici.",
        "week_line": "Blocages respectés : {kept}, quittés avant la fin : {left}",
        "prayers_hint": "Choisissez quand chaque blocage commence et combien de temps il dure.",
        "col_after": "Début après l'adhan", "col_length": "Durée", "col_fix": "Corriger l'heure",
        "fix_hint": "Utilisez « Corriger l'heure » si les horaires de votre mosquée diffèrent de quelques minutes.",
        "friday": "Durée du vendredi (Joumoua)",
        "search_city": "Cherchez votre ville", "no_city": "Ville introuvable. Essayez une autre orthographe ou une plus grande ville proche.",
        "current_city": "Horaires de prière pour {city}",
        "method": "Méthode de calcul",
        "strict_title_off": "Bloquer aussi les réglages",
        "strict_text": "En mode strict, vous ne pouvez plus désactiver un blocage, changer les heures ni quitter l'application avant la fin de la durée choisie. Vous pouvez la prolonger, pas la raccourcir.",
        "strict_on": "Le mode strict est activé", "strict_until": "Jusqu'au {date}",
        "strict_days": "{n} jours", "strict_day": "1 jour", "strict_start": "Activer le mode strict",
        "strict_extend": "Prolonger",
        "strict_confirm": "Activer le mode strict jusqu'au {date} ? C'est irréversible.",
        "strict_yes": "Oui, activer", "cancel": "Annuler",
        "strict_note_exit": "La sortie d'urgence est activée : vous pouvez quitter un blocage en tapant une phrase.",
        "strict_note_noexit": "La sortie d'urgence est désactivée : impossible de quitter un blocage avant la fin. Vous pouvez toujours éteindre le PC.",
        "strict_blocked": "Mode strict activé jusqu'au {date} : ce réglage ne peut pas être modifié.",
        "strict_need_city": "Choisissez d'abord votre ville, pour que les blocages soient à la bonne heure.",
        "language": "Langue", "lock_type": "Utiliser aussi l'écran de verrouillage Windows",
        "lock_type_hint": "Plus strict : Windows est aussi verrouillé pendant la prière, et se reverrouille si vous ouvrez la session.",
        "warn": "Me prévenir avant un blocage", "warn_hint": "Le temps d'enregistrer votre travail.",
        "exit": "Sortie d'urgence", "exit_hint": "Permet de quitter un blocage en tapant une phrase.",
        "auto": "Démarrer avec Windows", "auto_hint": "Sinon, rien n'est bloqué tant que l'application n'est pas ouverte.",
        "test": "Essayer l'écran de blocage", "test_hint": "Bloque le PC pendant 20 secondes.", "test_btn": "Essayer",
        "warn_title": "Blocage {prayer} dans {n} min", "warn_text": "Enregistrez votre travail et préparez-vous à prier.",
        "tray_open": "Ouvrir IqamaLock", "tray_quit": "Quitter", "tray_strict": "Le mode strict est activé",
        "tray_running": "IqamaLock est toujours actif", "tray_running_text": "Il se trouve à côté de l'horloge.",
        "opens_at": "Votre PC s'ouvre à {time}", "time_to_pray": "C'est l'heure de prier",
        "emergency": "Urgence", "em_title": "Est-ce une vraie urgence ?",
        "em_text": "Tapez cette phrase pour ouvrir votre PC :",
        "em_sentence": "J'ai une urgence et je prierai dès que possible",
        "em_open": "Ouvrir mon PC", "em_back": "Retour",
        "m_fajr": "Accomplis la prière du déclin du soleil jusqu'à l'obscurité de la nuit, et la récitation de l'aube.",
        "m_dhuhr": "La prière est prescrite aux croyants à des heures fixes.",
        "m_asr": "Soyez assidus aux prières et à la prière du milieu, et tenez-vous devant Dieu avec dévotion.",
        "m_maghrib": "Accomplis la prière pour te souvenir de Moi.",
        "m_isha": "Cherchez secours dans la patience et la prière.",
        "quran": "Coran {ref}",
    },
}


class Translator:
    def __init__(self, language: str):
        self.language = language if language in TEXT else "en"

    @property
    def rtl(self) -> bool:
        return self.language in RTL

    def __call__(self, key: str, **values) -> str:
        return TEXT[self.language][key].format(**values)

    def days(self, n: int) -> str:
        if n == 1:
            return self("strict_day")
        if self.language == "ar" and n > 10:
            return f"{n} يومًا"
        return self("strict_days", n=n)


def matches(typed: str, sentence: str) -> bool:
    """Compare without minding case, spacing, punctuation or curly quotes."""
    def plain(s):
        return "".join(c for c in s.casefold() if c.isalnum())
    return plain(typed) == plain(sentence)
