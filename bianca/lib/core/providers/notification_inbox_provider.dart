import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _kInboxKey = 'nexus_notification_inbox';
const _kMaxStored = 100;

class NotificationEntry {
  final String id;
  final String agentId;
  final String title;
  final String body;
  final DateTime receivedAt;
  final bool isRead;

  const NotificationEntry({
    required this.id,
    required this.agentId,
    required this.title,
    required this.body,
    required this.receivedAt,
    this.isRead = false,
  });

  NotificationEntry copyWith({bool? isRead}) => NotificationEntry(
        id: id,
        agentId: agentId,
        title: title,
        body: body,
        receivedAt: receivedAt,
        isRead: isRead ?? this.isRead,
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'agentId': agentId,
        'title': title,
        'body': body,
        'receivedAt': receivedAt.toIso8601String(),
        'isRead': isRead,
      };

  factory NotificationEntry.fromJson(Map<String, dynamic> json) =>
      NotificationEntry(
        id: json['id'] as String,
        agentId: json['agentId'] as String,
        title: json['title'] as String,
        body: json['body'] as String,
        receivedAt: DateTime.tryParse(json['receivedAt'] as String? ?? '') ??
            DateTime.now(),
        isRead: json['isRead'] as bool? ?? false,
      );
}

class NotificationInboxNotifier extends Notifier<List<NotificationEntry>> {
  @override
  List<NotificationEntry> build() => [];

  Future<void> hydrate() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(_kInboxKey);
      if (raw == null) return;
      final list = jsonDecode(raw) as List<dynamic>;
      state = list
          .whereType<Map<String, dynamic>>()
          .map(NotificationEntry.fromJson)
          .toList()
        ..sort((a, b) => b.receivedAt.compareTo(a.receivedAt));
    } catch (_) {}
  }

  void add(NotificationEntry entry) {
    // Avoid duplicates (same proactive message re-fetched before seen).
    if (state.any((e) => e.id == entry.id)) return;
    state = [entry, ...state];
    _persist();
  }

  void markRead(String id) {
    state = [
      for (final e in state) e.id == id ? e.copyWith(isRead: true) : e,
    ];
    _persist();
  }

  void markAllRead() {
    if (state.every((e) => e.isRead)) return;
    state = [for (final e in state) e.copyWith(isRead: true)];
    _persist();
  }

  Future<void> _persist() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final trimmed = state.take(_kMaxStored).toList();
      await prefs.setString(
        _kInboxKey,
        jsonEncode(trimmed.map((e) => e.toJson()).toList()),
      );
    } catch (_) {}
  }
}

final notificationInboxProvider =
    NotifierProvider<NotificationInboxNotifier, List<NotificationEntry>>(
  NotificationInboxNotifier.new,
);

final unreadNotificationCountProvider = Provider<int>((ref) {
  return ref.watch(notificationInboxProvider).where((n) => !n.isRead).length;
});
