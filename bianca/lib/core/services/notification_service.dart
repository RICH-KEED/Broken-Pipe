import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter/material.dart';
import '../providers/agent_provider.dart';
import '../theme/app_theme.dart';

class NotificationService {
  static final NotificationService _instance = NotificationService._internal();
  factory NotificationService() => _instance;
  NotificationService._internal();

  final FlutterLocalNotificationsPlugin _notificationsPlugin = FlutterLocalNotificationsPlugin();

  Future<void> init() async {
    const AndroidInitializationSettings androidSettings = AndroidInitializationSettings('@drawable/ic_stat_heart');
    const DarwinInitializationSettings iosSettings = DarwinInitializationSettings(
      requestAlertPermission: true,
      requestBadgePermission: true,
      requestSoundPermission: true,
    );
    const InitializationSettings initSettings = InitializationSettings(android: androidSettings, iOS: iosSettings);

    await _notificationsPlugin.initialize(settings: initSettings);
  }

  Future<void> requestPermissions() async {
    final AndroidFlutterLocalNotificationsPlugin? androidImplementation = _notificationsPlugin.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();
    await androidImplementation?.requestNotificationsPermission();
  }

  Future<void> showNotification({required int id, required String title, required String body, required AgentType agent}) async {
    final Color ledColor = agent == AgentType.bianca ? AppTheme.biancaAccent : AppTheme.ericAccent;

    final AndroidNotificationDetails androidDetails = AndroidNotificationDetails(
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

    final NotificationDetails details = NotificationDetails(android: androidDetails, iOS: const DarwinNotificationDetails());

    await _notificationsPlugin.show(id: id, title: title, body: body, notificationDetails: details);
  }
}
