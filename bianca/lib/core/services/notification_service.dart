import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

import '../providers/agent_provider.dart';
import '../theme/app_theme.dart';

class NotificationService {
  static final NotificationService _instance = NotificationService._internal();
  factory NotificationService() => _instance;
  NotificationService._internal();

  final FlutterLocalNotificationsPlugin _notificationsPlugin =
      FlutterLocalNotificationsPlugin();

  // Emits the agent ID string ('bianca' or 'eric') when a notification is tapped.
  final StreamController<String> _tapController =
      StreamController<String>.broadcast();
  Stream<String> get onNotificationTapped => _tapController.stream;

  Future<void> init() async {
    const AndroidInitializationSettings androidSettings =
        AndroidInitializationSettings('@drawable/ic_stat_heart');
    const DarwinInitializationSettings iosSettings =
        DarwinInitializationSettings(
      requestAlertPermission: true,
      requestBadgePermission: true,
      requestSoundPermission: true,
    );
    const InitializationSettings initSettings =
        InitializationSettings(android: androidSettings, iOS: iosSettings);

    await _notificationsPlugin.initialize(
      settings: initSettings,
      onDidReceiveNotificationResponse: (NotificationResponse response) {
        final payload = response.payload;
        if (payload != null && payload.isNotEmpty) {
          _tapController.add(payload);
        }
      },
    );
  }

  Future<void> requestPermissions() async {
    final AndroidFlutterLocalNotificationsPlugin? androidImpl =
        _notificationsPlugin
            .resolvePlatformSpecificImplementation<
                AndroidFlutterLocalNotificationsPlugin>();
    await androidImpl?.requestNotificationsPermission();
  }

  /// Show a notification without needing to know the agent type.
  /// Used by FCM foreground/background handlers.
  Future<void> showRawNotification({
    required String title,
    required String body,
    int id = 9999,
  }) async {
    const AndroidNotificationDetails androidDetails =
        AndroidNotificationDetails(
      'nexus_proactive_channel',
      'NEXUS Proactive Messages',
      channelDescription: 'Notifications from NEXUS AI Agents',
      importance: Importance.max,
      priority: Priority.high,
      icon: '@drawable/ic_stat_heart',
      styleInformation: BigTextStyleInformation(''),
    );
    const NotificationDetails details =
        NotificationDetails(android: androidDetails, iOS: DarwinNotificationDetails());
    await _notificationsPlugin.show(
      id: id,
      title: title,
      body: body,
      notificationDetails: details,
    );
  }

  Future<void> showNotification({
    required int id,
    required String title,
    required String body,
    required AgentType agent,
  }) async {
    final Color ledColor =
        agent == AgentType.bianca ? AppTheme.biancaAccent : AppTheme.ericAccent;
    final String agentPayload = agent.name.toLowerCase();

    final AndroidNotificationDetails androidDetails =
        AndroidNotificationDetails(
      'nexus_proactive_channel',
      'NEXUS Proactive Messages',
      channelDescription: 'Notifications from NEXUS AI Agents',
      importance: Importance.max,
      priority: Priority.high,
      color: ledColor,
      ledColor: ledColor,
      ledOnMs: 1000,
      ledOffMs: 500,
      icon: '@drawable/ic_stat_heart',
      styleInformation: BigTextStyleInformation(body),
    );

    final NotificationDetails details = NotificationDetails(
      android: androidDetails,
      iOS: const DarwinNotificationDetails(),
    );

    await _notificationsPlugin.show(
      id: id,
      title: title,
      body: body,
      notificationDetails: details,
      payload: agentPayload,
    );
  }
}
