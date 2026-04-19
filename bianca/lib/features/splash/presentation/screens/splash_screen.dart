import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/providers/agent_provider.dart';
import '../../../../core/providers/notification_inbox_provider.dart';
import '../../../../core/theme/app_theme.dart';

class SplashScreen extends ConsumerStatefulWidget {
  const SplashScreen({super.key});

  @override
  ConsumerState<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends ConsumerState<SplashScreen>
    with SingleTickerProviderStateMixin {
  late final AnimationController _ctrl;
  late final Animation<double> _fade;
  late final Animation<double> _scale;

  @override
  void initState() {
    super.initState();
    _ctrl = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 700),
    );
    _fade = CurvedAnimation(parent: _ctrl, curve: Curves.easeIn);
    _scale = Tween<double>(begin: 0.82, end: 1.0)
        .animate(CurvedAnimation(parent: _ctrl, curve: Curves.easeOutBack));
    _ctrl.forward();
    _initialize();
  }

  Future<void> _initialize() async {
    await Future.wait([
      ref.read(currentAgentProvider.notifier).hydrateFromDisk(),
      ref.read(notificationInboxProvider.notifier).hydrate(),
      // Minimum display time so the splash doesn't flash on fast devices.
      Future<void>.delayed(const Duration(milliseconds: 1400)),
    ]);
    if (mounted) context.go('/');
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      body: Center(
        child: FadeTransition(
          opacity: _fade,
          child: ScaleTransition(
            scale: _scale,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                // Logo circle
                Container(
                  width: 88,
                  height: 88,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    gradient: RadialGradient(
                      colors: [
                        AppTheme.biancaAccent.withOpacity(0.35),
                        AppTheme.ericAccent.withOpacity(0.08),
                      ],
                    ),
                    border: Border.all(
                      color: AppTheme.biancaAccent.withOpacity(0.45),
                      width: 1.5,
                    ),
                  ),
                  child: const Icon(
                    Icons.psychology_outlined,
                    size: 42,
                    color: AppTheme.foreground,
                  ),
                ),
                const SizedBox(height: 28),
                const Text(
                  'NEXUS',
                  style: TextStyle(
                    fontSize: 34,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 9,
                    color: AppTheme.foreground,
                  ),
                ),
                const SizedBox(height: 6),
                const Text(
                  'AI COMPANION',
                  style: TextStyle(
                    fontSize: 11,
                    letterSpacing: 5,
                    color: AppTheme.mutedForeground,
                  ),
                ),
                const SizedBox(height: 52),
                SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(
                    strokeWidth: 1.8,
                    color: AppTheme.biancaAccent.withOpacity(0.65),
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
