import 'dart:async';
import 'dart:ui';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/providers/agent_provider.dart';
import '../../../../core/providers/notification_inbox_provider.dart';
import '../../../../core/providers/proactive_provider.dart';
import '../../../../core/services/nexus_chat_api.dart';
import '../../../../core/services/notification_service.dart';
import '../../../../core/theme/app_theme.dart';

class ChatMessage {
  final String text;
  final bool isMe;
  final bool isProactive;
  ChatMessage(this.text, this.isMe, {this.isProactive = false});
}

// ─── Animated bubble wrapper ──────────────────────────────────────────────────
class _AnimatedBubble extends StatefulWidget {
  final Widget child;
  final bool fromRight;
  const _AnimatedBubble({required this.child, required this.fromRight});

  @override
  State<_AnimatedBubble> createState() => _AnimatedBubbleState();
}

class _AnimatedBubbleState extends State<_AnimatedBubble>
    with SingleTickerProviderStateMixin {
  late final AnimationController _ctrl;
  late final Animation<double> _opacity;
  late final Animation<Offset> _slide;
  late final Animation<double> _scale;

  @override
  void initState() {
    super.initState();
    _ctrl = AnimationController(
        vsync: this, duration: const Duration(milliseconds: 320));
    _opacity = CurvedAnimation(parent: _ctrl, curve: Curves.easeOut);
    _slide = Tween<Offset>(
      begin: Offset(widget.fromRight ? 0.12 : -0.12, 0.06),
      end: Offset.zero,
    ).animate(CurvedAnimation(parent: _ctrl, curve: Curves.easeOutCubic));
    _scale = Tween<double>(begin: 0.92, end: 1.0)
        .animate(CurvedAnimation(parent: _ctrl, curve: Curves.easeOutBack));
    _ctrl.forward();
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => FadeTransition(
        opacity: _opacity,
        child: SlideTransition(
          position: _slide,
          child: ScaleTransition(scale: _scale, child: widget.child),
        ),
      );
}

// ─── Typing indicator (3 bouncing dots) ──────────────────────────────────────
class _TypingIndicator extends StatefulWidget {
  final Color color;
  const _TypingIndicator({required this.color});

  @override
  State<_TypingIndicator> createState() => _TypingIndicatorState();
}

class _TypingIndicatorState extends State<_TypingIndicator>
    with SingleTickerProviderStateMixin {
  late final AnimationController _ctrl;

  @override
  void initState() {
    super.initState();
    _ctrl = AnimationController(
        vsync: this, duration: const Duration(milliseconds: 900))
      ..repeat();
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.only(bottom: 12),
        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
        decoration: BoxDecoration(
          color: AppTheme.surface.withOpacity(0.6),
          borderRadius:
              BorderRadius.circular(20).copyWith(bottomLeft: Radius.zero),
          border: Border.all(color: Colors.white10),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: List.generate(3, (i) {
            return AnimatedBuilder(
              animation: _ctrl,
              builder: (_, __) {
                final t = (_ctrl.value - i * 0.18).clamp(0.0, 1.0);
                final y = -4.0 * (1 - (2 * t - 1).abs()).clamp(0.0, 1.0);
                return Transform.translate(
                  offset: Offset(0, y),
                  child: Container(
                    margin: const EdgeInsets.symmetric(horizontal: 3),
                    width: 7,
                    height: 7,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: widget.color.withOpacity(0.8),
                    ),
                  ),
                );
              },
            );
          }),
        ),
      ),
    );
  }
}

class ChatScreen extends ConsumerStatefulWidget {
  const ChatScreen({super.key});

  @override
  ConsumerState<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends ConsumerState<ChatScreen>
    with WidgetsBindingObserver {
  final TextEditingController _textController = TextEditingController();
  final ScrollController _scrollController = ScrollController();

  final Map<AgentType, List<ChatMessage>> _messages = {
    AgentType.bianca: [],
    AgentType.eric: [],
  };

  bool _loading = false;
  Timer? _proactiveTimer;
  StreamSubscription<String>? _notifTapSub;

  String _conversationId(AgentType agent) =>
      'flutter-${agent.name.toLowerCase()}';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    NotificationService().requestPermissions();

    // Switch to the tapped agent when the user taps a system notification.
    _notifTapSub = NotificationService().onNotificationTapped.listen((agentId) {
      final agent =
          agentId == 'bianca' ? AgentType.bianca : AgentType.eric;
      ref.read(currentAgentProvider.notifier).setAgent(agent);
    });

    WidgetsBinding.instance.addPostFrameCallback((_) async {
      // Hydrate agent selection from disk as a safety fallback
      // (primary hydration happens in SplashScreen).
      await ref.read(currentAgentProvider.notifier).hydrateFromDisk();
      _loadHistories();
      _checkProactive();
    });

    _proactiveTimer = Timer.periodic(
      const Duration(seconds: 10),
      (_) => _checkProactive(),
    );
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _proactiveTimer?.cancel();
    _notifTapSub?.cancel();
    _textController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _checkProactive();
    }
  }

  Future<void> _checkProactive() async {
    if (!mounted) return;
    await ref.read(proactivePendingProvider.notifier).fetch();
    if (!mounted) return;

    final pending =
        List<ProactiveMsg>.from(ref.read(proactivePendingProvider));
    final currentAgent = ref.read(currentAgentProvider);

    for (final msg in pending) {
      if (!mounted) return;
      if (msg.agentId.toLowerCase() == currentAgent.name.toLowerCase()) {
        setState(() {
          _messages[currentAgent]!
              .add(ChatMessage(msg.content, false, isProactive: true));
        });
        _scrollToEnd();
      } else {
        final notifAgent = msg.agentId.toLowerCase() == 'bianca'
            ? AgentType.bianca
            : AgentType.eric;

        await NotificationService().showNotification(
          id: msg.id.hashCode,
          title: msg.agentId.toUpperCase(),
          body: msg.content,
          agent: notifAgent,
        );

        // Persist to the in-app notification inbox.
        ref.read(notificationInboxProvider.notifier).add(
              NotificationEntry(
                id: msg.id,
                agentId: notifAgent.name.toLowerCase(),
                title: msg.agentId.toUpperCase(),
                body: msg.content,
                receivedAt: msg.createdAt,
              ),
            );
      }
      await ref.read(proactivePendingProvider.notifier).markSeen(msg.id);
    }
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scrollController.hasClients) return;
      final max = _scrollController.position.maxScrollExtent;
      if (max <= 0) return;
      _scrollController.jumpTo(max);
    });
  }

  Future<void> _loadHistories() async {
    for (final agent in [AgentType.bianca, AgentType.eric]) {
      try {
        final rows = await NexusChatApi.instance.fetchHistory(
          conversationId: _conversationId(agent),
        );
        if (!mounted) return;
        final list = rows
            .where((r) => r.role == 'user' || r.role == 'assistant')
            .map((r) => ChatMessage(r.text, r.role == 'user'))
            .toList();
        setState(() => _messages[agent] = list);
      } on DioException {
        // Backend unreachable or returned an error — start with empty history.
        continue;
      }
    }
    _scrollToEnd();
  }

  Future<void> _sendMessage() async {
    final text = _textController.text.trim();
    if (text.isEmpty || _loading) return;
    final agent = ref.read(currentAgentProvider);

    setState(() {
      _messages[agent]!.add(ChatMessage(text, true));
      _loading = true;
      _textController.clear();
    });
    _scrollToEnd();

    final cid = _conversationId(agent);
    unawaited(NexusChatApi.instance.ingestUserLine(conversationId: cid, text: text));

    try {
      final reply = await NexusChatApi.instance.chat(
        conversationId: cid,
        agentId: agent.name,
        message: text,
        userId: 'flutter-mobile',
      );
      if (!mounted) return;
      setState(() {
        _messages[agent]!.add(ChatMessage(reply, false));
        _loading = false;
      });
      _scrollToEnd();
    } on DioException catch (e) {
      if (!mounted) return;
      setState(() => _loading = false);
      final detail = e.response?.data;
      String msg = e.message ?? 'Network error';
      if (detail is Map && detail['detail'] != null) {
        msg = detail['detail'].toString();
      } else if (detail is String) {
        msg = detail;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(msg.length > 300 ? '${msg.substring(0, 300)}…' : msg),
          duration: const Duration(seconds: 8),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _loading = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('$e')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final currentAgent = ref.watch(currentAgentProvider);
    final messages = _messages[currentAgent]!;
    final keyboard = MediaQuery.viewInsetsOf(context).bottom;

    return Scaffold(
      backgroundColor: AppTheme.background,
      resizeToAvoidBottomInset: false,
      appBar: _buildAppBar(currentAgent),
      body: AnimatedPadding(
        duration: const Duration(milliseconds: 140),
        curve: Curves.easeOut,
        padding: EdgeInsets.only(bottom: keyboard),
        child: Stack(
          children: [
            // Background glow
            AnimatedPositioned(
              duration: const Duration(seconds: 1),
              top: -100,
              right: currentAgent == AgentType.bianca
                  ? -100
                  : MediaQuery.sizeOf(context).width - 200,
              child: AnimatedContainer(
                duration: const Duration(seconds: 1),
                width: 300,
                height: 300,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: currentAgent.color.withOpacity(0.15),
                ),
                child: BackdropFilter(
                  filter: ImageFilter.blur(sigmaX: 50, sigmaY: 50),
                  child: const SizedBox(),
                ),
              ),
            ),
            Column(
              children: [
                Expanded(
                  child: messages.isEmpty && !_loading
                      ? Center(
                          child: Icon(
                            currentAgent == AgentType.bianca
                                ? Icons.favorite_outline
                                : Icons.menu_book_outlined,
                            size: 56,
                            color: currentAgent.color.withOpacity(0.35),
                          ),
                        )
                      : ListView.builder(
                          controller: _scrollController,
                          keyboardDismissBehavior:
                              ScrollViewKeyboardDismissBehavior.onDrag,
                          padding: const EdgeInsets.symmetric(
                              horizontal: 16, vertical: 24),
                          itemCount: messages.length + (_loading ? 1 : 0),
                          itemBuilder: (context, index) {
                            if (_loading && index == messages.length) {
                              return _TypingIndicator(
                                  color: currentAgent.color);
                            }
                            return _buildMessageBubble(
                                messages[index], currentAgent);
                          },
                        ),
                ),
                _buildBottomInput(currentAgent),
              ],
            ),
          ],
        ),
      ),
    );
  }

  PreferredSizeWidget _buildAppBar(AgentType currentAgent) {
    return PreferredSize(
      preferredSize: const Size.fromHeight(60),
      child: ClipRRect(
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 10, sigmaY: 10),
          child: AppBar(
            backgroundColor: AppTheme.surface.withOpacity(0.5),
            elevation: 0,
            leading: IconButton(
              icon: const Icon(Icons.swap_horiz),
              onPressed: _loading
                  ? null
                  : () {
                      ref.read(currentAgentProvider.notifier).switchAgent();
                      _scrollToEnd();
                    },
            ),
            title: AnimatedSwitcher(
              duration: const Duration(milliseconds: 300),
              child: Column(
                key: ValueKey(currentAgent),
                children: [
                  Text(
                    currentAgent.name,
                    style: TextStyle(
                      color: currentAgent.color,
                      fontWeight: FontWeight.bold,
                      letterSpacing: 2,
                    ),
                  ),
                  Text(
                    currentAgent.subtitle,
                    style: TextStyle(
                      color: AppTheme.mutedForeground,
                      fontSize: 12,
                    ),
                  ),
                ],
              ),
            ),
            actions: [
              _NotificationBell(currentAgent: currentAgent),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildMessageBubble(ChatMessage msg, AgentType currentAgent) {
    final bubbleColor = msg.isMe
        ? currentAgent.color.withOpacity(0.15)
        : AppTheme.surface.withOpacity(0.6);
    final borderColor = msg.isProactive
        ? currentAgent.color.withOpacity(0.8)
        : msg.isMe
            ? currentAgent.color.withOpacity(0.3)
            : Colors.white10;

    final bubble = Container(
      margin: const EdgeInsets.only(bottom: 4),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      constraints:
          BoxConstraints(maxWidth: MediaQuery.sizeOf(context).width * 0.75),
      decoration: BoxDecoration(
        color: msg.isProactive
            ? currentAgent.color.withOpacity(0.08)
            : bubbleColor,
        borderRadius: BorderRadius.circular(20).copyWith(
          bottomRight: msg.isMe ? const Radius.circular(0) : null,
          bottomLeft: !msg.isMe ? const Radius.circular(0) : null,
        ),
        border: Border.all(color: borderColor, width: msg.isProactive ? 1.4 : 1),
        boxShadow: msg.isProactive
            ? [
                BoxShadow(
                  color: currentAgent.color.withOpacity(0.25),
                  blurRadius: 16,
                  spreadRadius: 2,
                )
              ]
            : null,
      ),
      child: Text(
        msg.text,
        style: const TextStyle(color: AppTheme.foreground, height: 1.4),
      ),
    );

    return _AnimatedBubble(
      fromRight: msg.isMe,
      child: Align(
        alignment: msg.isMe ? Alignment.centerRight : Alignment.centerLeft,
        child: Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: msg.isProactive
              ? Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Padding(
                      padding: const EdgeInsets.only(left: 6, bottom: 4),
                      child: Text(
                        currentAgent.name,
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.bold,
                          color: currentAgent.color.withOpacity(0.7),
                          letterSpacing: 1.5,
                        ),
                      ),
                    ),
                    bubble,
                  ],
                )
              : bubble,
        ),
      ),
    );
  }

  Widget _buildBottomInput(AgentType currentAgent) {
    return ClipRRect(
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 20, sigmaY: 20),
        child: Container(
          padding: EdgeInsets.only(
            left: 16,
            right: 8,
            top: 12,
            bottom: MediaQuery.paddingOf(context).bottom + 12,
          ),
          decoration: BoxDecoration(
            color: AppTheme.surface.withOpacity(0.4),
            border: const Border(top: BorderSide(color: Colors.white10)),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                child: TextField(
                  controller: _textController,
                  enabled: !_loading,
                  minLines: 1,
                  maxLines: 6,
                  keyboardType: TextInputType.multiline,
                  textCapitalization: TextCapitalization.sentences,
                  style: const TextStyle(color: AppTheme.foreground),
                  decoration: InputDecoration(
                    hintText: _loading
                        ? 'Waiting…'
                        : 'Message ${currentAgent.name}...',
                    hintStyle:
                        TextStyle(color: AppTheme.mutedForeground),
                    fillColor: Colors.transparent,
                    focusedBorder: OutlineInputBorder(
                      borderSide:
                          BorderSide(color: currentAgent.color),
                      borderRadius: BorderRadius.circular(24),
                    ),
                    enabledBorder: OutlineInputBorder(
                      borderSide:
                          const BorderSide(color: Colors.white10),
                      borderRadius: BorderRadius.circular(24),
                    ),
                    contentPadding: const EdgeInsets.symmetric(
                        horizontal: 20, vertical: 14),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              AnimatedContainer(
                duration: const Duration(milliseconds: 300),
                margin: const EdgeInsets.only(bottom: 4),
                decoration: BoxDecoration(
                  color: currentAgent.color.withOpacity(0.2),
                  shape: BoxShape.circle,
                ),
                child: IconButton(
                  icon: _loading
                      ? SizedBox(
                          width: 22,
                          height: 22,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: currentAgent.color,
                          ),
                        )
                      : Icon(Icons.send_rounded,
                          color: currentAgent.color),
                  onPressed: _loading ? null : _sendMessage,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

// ─── Notification bell with unread badge ─────────────────────────────────────
class _NotificationBell extends ConsumerWidget {
  final AgentType currentAgent;
  const _NotificationBell({required this.currentAgent});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final unread = ref.watch(unreadNotificationCountProvider);

    return Stack(
      clipBehavior: Clip.none,
      children: [
        IconButton(
          icon: const Icon(Icons.notifications_outlined),
          onPressed: () {
            ref.read(notificationInboxProvider.notifier).markAllRead();
            context.push('/inbox');
          },
        ),
        if (unread > 0)
          Positioned(
            right: 6,
            top: 6,
            child: IgnorePointer(
              child: Container(
                padding: const EdgeInsets.all(3),
                decoration: BoxDecoration(
                  color: currentAgent.color,
                  shape: BoxShape.circle,
                  border: Border.all(
                    color: AppTheme.background,
                    width: 1.5,
                  ),
                ),
                constraints:
                    const BoxConstraints(minWidth: 17, minHeight: 17),
                child: Text(
                  unread > 9 ? '9+' : '$unread',
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 9,
                    fontWeight: FontWeight.bold,
                  ),
                  textAlign: TextAlign.center,
                ),
              ),
            ),
          ),
      ],
    );
  }
}
