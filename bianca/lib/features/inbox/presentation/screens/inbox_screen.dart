import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/theme/app_theme.dart';
import '../../../../core/providers/agent_provider.dart';

class ProactiveMessage {
  final String text;
  final AgentType agent;
  final String time;
  final bool isRead;

  ProactiveMessage(this.text, this.agent, this.time, this.isRead);
}

class InboxScreen extends ConsumerWidget {
  const InboxScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final List<ProactiveMessage> messages = [
      ProactiveMessage("I noticed you were stressed yesterday. How are you feeling this morning?", AgentType.bianca, "10:00 AM", false),
      ProactiveMessage("Time for your daily reflection exercise. Ready to begin?", AgentType.eric, "09:00 AM", true),
    ];

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.pop(),
        ),
        title: const Text('Proactive Inbox', style: TextStyle(fontWeight: FontWeight.bold)),
      ),
      body: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: messages.length,
        itemBuilder: (context, index) {
          final msg = messages[index];
          return _buildInboxCard(msg);
        },
      ),
    );
  }

  Widget _buildInboxCard(ProactiveMessage msg) {
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      decoration: BoxDecoration(
        color: AppTheme.surface.withOpacity(0.5),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: msg.isRead ? Colors.white10 : msg.agent.color.withOpacity(0.5),
          width: msg.isRead ? 1 : 1.5,
        ),
        boxShadow: msg.isRead ? [] : [
          BoxShadow(
            color: msg.agent.color.withOpacity(0.1),
            blurRadius: 20,
            spreadRadius: 1,
          )
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(16),
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 10, sigmaY: 10),
          child: Padding(
            padding: const EdgeInsets.all(16.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Row(
                      children: [
                        CircleAvatar(
                          radius: 12,
                          backgroundColor: msg.agent.color.withOpacity(0.2),
                          child: Icon(Icons.psychology, size: 14, color: msg.agent.color),
                        ),
                        const SizedBox(width: 8),
                        Text(
                          msg.agent.name,
                          style: TextStyle(
                            color: msg.agent.color,
                            fontWeight: FontWeight.bold,
                            fontSize: 12,
                            letterSpacing: 1,
                          ),
                        ),
                      ],
                    ),
                    Text(
                      msg.time,
                      style: TextStyle(
                        color: AppTheme.mutedForeground,
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  msg.text,
                  style: TextStyle(
                    color: AppTheme.foreground,
                    fontSize: 15,
                    height: 1.4,
                    fontWeight: msg.isRead ? FontWeight.normal : FontWeight.w600,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
