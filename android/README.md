# IqamaLock for Android

Covers the phone at prayer time and opens it again when the time is over. Android 8 or later.

<img src="../docs/phone-today.png" width="260" alt="Today"> <img src="../docs/phone-lock.png" width="260" alt="The lock">

- The same prayer times, cities and strict mode as the Windows program, worked out on the phone. The app has no internet permission.
- **Use my location** finds your city and country, and follows you when you travel and open the app. The rough location is enough; the exact one helps the phone find it faster. The phone's own location service (often Google's) finds the place.
- **Phone calls inside the lock.** You can call, answer and hang up while the lock stays on the screen. Emergency numbers such as 112 open the phone's own app, because Android allows nothing else.
- English, Arabic and French. Light and dark themes.

## Set up

1. Install the APK and press "Use my location", or search for your city.
2. Allow **Show over other apps**. Without it nothing can be locked.
   On Android 13 or later the switch may be grey. Open the app's info page, tap the three dots, choose **Allow restricted settings**, and try again.
3. Allow **Notifications** and **Work in the background**.
4. Settings > Try the lock screen.

Some phones (Xiaomi, Huawei, Oppo, Samsung and others) also have their own battery list. If a lock doesn't start, allow the app there too: see [dontkillmyapp.com](https://dontkillmyapp.com).

## What it can't stop

It helps you keep a promise to yourself. It isn't a security product.

- An emergency number opens the phone's own app for 15 seconds, or until that call ends. An internet call (WhatsApp and others) uncovers the phone while it rings, for a minute at most; once answered it goes on under the lock.
- The phone can always be restarted. The lock comes back afterwards.
- Android's own Settings hide windows like this one, so the lock needs a moment to come back over them.
- Strict mode locks the app's settings, but Android doesn't let an app stop you from uninstalling it.

## Build

Open this folder in Android Studio, or run `gradle assembleDebug` with Gradle 8.9 and Java 17. GitHub builds every change and tries it on two virtual phones: it waits for a real lock, tries to get past it, and rings the phone. See `ci/check.py`.
