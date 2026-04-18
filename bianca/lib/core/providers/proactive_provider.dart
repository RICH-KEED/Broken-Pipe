import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../services/nexus_chat_api.dart';

class ProactiveMsg {
  final String id;
  final String agentId;
  final String content;
  final DateTime createdAt;

  ProactiveMsg({
    required this.id,
    required this.agentId,
    required this.content,
    required this.createdAt,
  });

  factory ProactiveMsg.fromJson(Map<String, dynamic> json) => ProactiveMsg(
        id: json['id'] as String,
        agentId: json['agent_id'] as String,
        content: json['content'] as String,
        createdAt:
            DateTime.tryParse(json['created_at'] as String? ?? '') ??
                DateTime.now(),
      );
}

class ProactiveNotifier extends Notifier<List<ProactiveMsg>> {
  @override
  List<ProactiveMsg> build() => [];

  Future<void> fetch() async {
    try {
      final raw = await NexusChatApi.instance.fetchPendingProactive();
      state = raw.map(ProactiveMsg.fromJson).toList();
    } catch (_) {}
  }

  Future<void> markSeen(String msgId) async {
    try {
      await NexusChatApi.instance.markProactiveSeen(msgId);
      state = state.where((m) => m.id != msgId).toList();
    } catch (_) {}
  }
}

final proactivePendingProvider =
    NotifierProvider<ProactiveNotifier, List<ProactiveMsg>>(
  ProactiveNotifier.new,
);
