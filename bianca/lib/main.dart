import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';

import 'core/router/app_router.dart';
import 'core/services/fcm_service.dart';
import 'core/services/notification_service.dart';
import 'core/theme/app_theme.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Prevent google_fonts from fetching fonts over the network at runtime.
  GoogleFonts.config.allowRuntimeFetching = false;

  // Firebase must be initialized before any Firebase service is used.
  await Firebase.initializeApp();

  // Local notification plugin setup (timeout guards against plugin hang).
  try {
    await NotificationService()
        .init()
        .timeout(const Duration(seconds: 5));
  } catch (_) {}

  // FCM: requests permission, retrieves device token, registers listeners.
  try {
    await FcmService()
        .initialize()
        .timeout(const Duration(seconds: 8));
  } catch (_) {}

  runApp(const ProviderScope(child: NexusApp()));
}

class NexusApp extends ConsumerWidget {
  const NexusApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(routerProvider);

    return MaterialApp.router(
      title: 'NEXUS Mobile',
      theme: AppTheme.darkTheme,
      routerConfig: router,
      debugShowCheckedModeBanner: false,
    );
  }
}
