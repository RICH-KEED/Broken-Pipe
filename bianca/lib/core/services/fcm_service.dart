// ═══════════════════════════════════════════════════════════════════════════
// FCM PUSH-NOTIFICATION SERVICE  (scaffold — NOT yet wired into the build)
// ═══════════════════════════════════════════════════════════════════════════
//
// This file is intentionally left inactive until a Firebase project is set up.
// The imports below are commented out to keep `flutter pub get` clean.
//
// ── SETUP CHECKLIST ─────────────────────────────────────────────────────────
//  1. Create a Firebase project at https://console.firebase.google.com
//  2. Add an Android app with package name:  com.alienx.bianca
//  3. Download google-services.json  →  android/app/google-services.json
//  4. In android/build.gradle.kts (project-level):
//       id("com.google.gms.google-services") version "4.4.0" apply false
//  5. In android/app/build.gradle.kts (app-level):
//       id("com.google.gms.google-services")
//  6. Uncomment pubspec.yaml lines (see comment there) and run:
//       flutter pub get
//  7. Uncomment the body of this file and call FcmService().initialize()
//     from main.dart after WidgetsFlutterBinding.ensureInitialized() and
//     Firebase.initializeApp().
// ════════════════════════════════════════════════════════════════════════════

// ignore_for_file: unused_import

/*

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'notification_service.dart';

/// Background message handler — must be a top-level function.
@pragma('vm:entry-point')
Future<void> _firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  await Firebase.initializeApp();
  final title = message.notification?.title ?? 'NEXUS';
  final body = message.notification?.body ?? '';
  if (body.isNotEmpty) {
    // NOTE: agent colour is unknown in background context; use a neutral call.
    // You can extend NotificationService to accept an optional agent parameter.
    await NotificationService().showRawNotification(title: title, body: body);
  }
}

/// FCM push notification service.
class FcmService {
  static final FcmService _instance = FcmService._internal();
  factory FcmService() => _instance;
  FcmService._internal();

  Future<void> initialize() async {
    // Register background handler before any other Firebase call.
    FirebaseMessaging.onBackgroundMessage(_firebaseMessagingBackgroundHandler);

    final messaging = FirebaseMessaging.instance;

    await messaging.requestPermission(
      alert: true,
      badge: true,
      sound: true,
    );

    // Retrieve the device token and send it to the backend so it can target
    // this device with push notifications.
    final token = await messaging.getToken();
    if (token != null) {
      // TODO: POST /v1/devices/register  { "token": token, "user_id": "flutter-mobile" }
      // ignore: avoid_print
      print('[FCM] Device token: $token');
    }

    // Refresh token listener (token can rotate).
    messaging.onTokenRefresh.listen((newToken) {
      // TODO: re-register with backend
      // ignore: avoid_print
      print('[FCM] Token refreshed: $newToken');
    });

    // Foreground messages — show a local notification via NotificationService.
    FirebaseMessaging.onMessage.listen((RemoteMessage message) {
      final title = message.notification?.title ?? 'NEXUS';
      final body = message.notification?.body ?? '';
      if (body.isNotEmpty) {
        NotificationService().showRawNotification(title: title, body: body);
      }
    });
  }
}

*/
