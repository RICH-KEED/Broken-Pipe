/// Launcher icon swap — stubbed until activity-alias approach is wired for release builds.
/// Currently a no-op; icon assets (launcher_icon_bianca / launcher_icon_eric) are ready.
final class LauncherIconBridge {
  LauncherIconBridge._();

  static Future<void> setAgentAlias(String agent) async {
    // No-op: activity-alias swapping breaks flutter run (debug tooling).
    // Will be re-enabled for release builds.
  }
}
