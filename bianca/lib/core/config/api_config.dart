/// Backend base URL for the NEXUS FastAPI app (`backend/` uvicorn).
///
/// **Android emulator** → host PC is [defaultHost] (`10.0.2.2`).
/// **Physical device** (same Wi‑Fi as PC) → use your PC’s LAN IP, e.g. `192.168.1.42`:
///
/// ```bash
/// flutter run --dart-define=API_HOST=192.168.1.42 --dart-define=API_PORT=8000
/// ```
///
/// Run the API bound to all interfaces so the phone can reach it:
///
/// ```bash
/// uvicorn app.main:app --host 0.0.0.0 --port 8000
/// ```
class ApiConfig {
  ApiConfig._();

  static const String _host = String.fromEnvironment(
    'API_HOST',
    defaultValue: '10.0.2.2',
  );

  static const String _port = String.fromEnvironment(
    'API_PORT',
    defaultValue: '8000',
  );

  static String get host => _host;
  static int get port => int.tryParse(_port) ?? 8000;

  /// e.g. `http://10.0.2.2:8000`
  static String get baseUrl => 'http://$_host:$_port';

  /// Token streaming chat (`README` in `backend/`)
  static String get chatWebSocketUrl => 'ws://$_host:$_port/ws/chat';

  static Uri chatHttpUri() => Uri.parse('$baseUrl/v1/chat');

  static Uri chatQueueUri() => Uri.parse('$baseUrl/v1/chat/queue');

  static Uri agentsUri() => Uri.parse('$baseUrl/v1/agents');

  static Uri healthUri() => Uri.parse('$baseUrl/healthz');
}
