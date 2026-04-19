import 'package:dio/dio.dart';

import '../config/api_config.dart';

/// HTTP client for NEXUS FastAPI (chat, history, ingest).
final class NexusChatApi {
  NexusChatApi._();

  static final NexusChatApi instance = NexusChatApi._();

  final Dio _dio = Dio(
    BaseOptions(
      baseUrl: ApiConfig.baseUrl,
      connectTimeout: const Duration(seconds: 20),
      receiveTimeout: const Duration(seconds: 120),
      headers: const {'Content-Type': 'application/json'},
    ),
  );

  /// Recent turns from **Neo4j** `Message` nodes (empty if 503 / new thread).
  Future<List<({String role, String text})>> fetchHistory({
    required String conversationId,
    int limit = 80,
  }) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/history/$conversationId',
        queryParameters: <String, dynamic>{'limit': limit},
      );
      final raw = res.data?['messages'];
      if (raw is! List) return [];
      final out = <({String role, String text})>[];
      for (final item in raw) {
        if (item is! Map) continue;
        final role = '${item['role'] ?? ''}'.toLowerCase().trim();
        final text = '${item['text'] ?? ''}'.trim();
        if (text.isEmpty) continue;
        out.add((role: role, text: text));
      }
      return out;
    } on DioException catch (e) {
      if (e.response?.statusCode == 503) {
        return [];
      }
      rethrow;
    }
  }

  Future<String> chat({
    required String conversationId,
    required String agentId,
    required String message,
    String? userId,
  }) async {
    final res = await _dio.post<Map<String, dynamic>>(
      '/v1/chat',
      data: <String, dynamic>{
        'conversation_id': conversationId,
        'agent_id': agentId,
        'message': message,
        if (userId != null) 'user_id': userId,
      },
    );
    final text = res.data?['text'] as String?;
    if (text == null || text.trim().isEmpty) {
      throw StateError('Empty reply from server');
    }
    return text.trim();
  }

  /// Fetches proactive messages that have not yet been delivered to [userId].
  Future<List<Map<String, dynamic>>> fetchPendingProactive({
    String userId = 'flutter-mobile',
  }) async {
    final resp = await _dio.get<Map<String, dynamic>>(
      '/v1/proactive/pending/$userId',
    );
    final List<dynamic> msgs = resp.data?['messages'] as List<dynamic>? ?? [];
    return msgs.cast<Map<String, dynamic>>();
  }

  /// Marks a proactive message as delivered/seen so it won't be re-fetched.
  Future<void> markProactiveSeen(String msgId) async {
    await _dio.post<void>('/v1/proactive/$msgId/seen');
  }

  /// Registers this device's FCM token with the backend so the server can
  /// send push notifications directly to this device.
  Future<void> registerDevice({
    required String fcmToken,
    String userId = 'flutter-mobile',
  }) async {
    try {
      await _dio.post<void>(
        '/v1/devices/register',
        data: <String, dynamic>{'user_id': userId, 'token': fcmToken},
      );
    } on DioException {
      // Best-effort — polling still works without a registered token.
    }
  }

  /// Stores the user line as a **MemoryChunk** in Neo4j (vector search on later turns).
  /// Needs **Ollama** embeddings on the server. `extract_relations: false` avoids an extra Groq call.
  Future<void> ingestUserLine({
    required String conversationId,
    required String text,
    bool extractRelations = false,
  }) async {
    try {
      await _dio.post<Map<String, dynamic>>(
        '/v1/ingest',
        data: <String, dynamic>{
          'conversation_id': conversationId,
          'text': text,
          'source': 'chat',
          'extract_relations': extractRelations,
        },
      );
    } on DioException {
      // Ollama/Neo4j down — chat still works; memory is best-effort.
    }
  }
}
