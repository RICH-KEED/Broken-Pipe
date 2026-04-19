import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';

import 'nexus_chat_api.dart';
import 'notification_service.dart';

/// Background handler — must be a top-level (non-class) function.
@pragma('vm:entry-point')
Future<void> _firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  await Firebase.initializeApp();
  final title = message.notification?.title ??
      message.data['agent_id']?.toString().toUpperCase() ??
      'NEXUS';
  final body = message.notification?.body ?? message.data['body'] ?? '';
  if (body.toString().isNotEmpty) {
    await NotificationService().showRawNotification(
      title: title.toString(),
      body: body.toString(),
    );
  }
}

class FcmService {
  static final FcmService _instance = FcmService._internal();
  factory FcmService() => _instance;
  FcmService._internal();

  Future<void> initialize() async {
    // Register background handler before any other Firebase call.
    FirebaseMessaging.onBackgroundMessage(_firebaseMessagingBackgroundHandler);

    final messaging = FirebaseMessaging.instance;

    // Request permission (iOS prompt; Android 13+ prompt handled here too).
    await messaging.requestPermission(
      alert: true,
      badge: true,
      sound: true,
    );

    // Retrieve the FCM device token and register it with the backend.
    final token = await messaging.getToken();
    if (token != null) {
      await _registerToken(token);
    }

    // Re-register when the token rotates (happens periodically).
    messaging.onTokenRefresh.listen(_registerToken);

    // Foreground messages — show a local notification so the user sees it
    // even while the app is open.
    FirebaseMessaging.onMessage.listen((RemoteMessage message) {
      final title = message.notification?.title ??
          message.data['agent_id']?.toString().toUpperCase() ??
          'NEXUS';
      final body =
          message.notification?.body ?? message.data['body'] ?? '';
      if (body.toString().isNotEmpty) {
        NotificationService().showRawNotification(
          title: title.toString(),
          body: body.toString(),
        );
      }
    });
  }

  Future<void> _registerToken(String token) async {
    try {
      await NexusChatApi.instance.registerDevice(fcmToken: token);
    } catch (_) {
      // Token registration is best-effort; the app works without it.
    }
  }
}
