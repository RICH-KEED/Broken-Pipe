import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class AppTheme {
  // Shadcn Rose Dark Colors
  static const Color background = Color(0xFF000000); // HSL(0, 0%, 0%)
  static const Color foreground = Color(0xFFFAFAFA); // HSL(0, 0%, 98%)
  static const Color surface = Color(0xFF262626); // HSL(0, 0%, 14.9%)
  static const Color muted = Color(0xFF262626);
  static const Color mutedForeground = Color(0xFFA1A1AA);
  
  // BIANCA Accent (Rose)
  static const Color biancaAccent = Color(0xFFE11D48); // HSL(346.8, 77.2%, 49.8%)
  
  // ERIC Accent (Cyan/Blue equivalent)
  static const Color ericAccent = Color(0xFF06B6D4);

  // Status Colors
  static const Color success = Color(0xFF10B981);
  static const Color warning = Color(0xFFF59E0B);
  static const Color error = Color(0xFFEF4444);

  static ThemeData get darkTheme {
    return ThemeData(
      brightness: Brightness.dark,
      scaffoldBackgroundColor: background,
      colorScheme: const ColorScheme.dark(
        primary: biancaAccent,
        secondary: ericAccent,
        surface: surface,
        onSurface: foreground,
        error: error,
      ),
      textTheme: GoogleFonts.interTextTheme(ThemeData.dark().textTheme).copyWith(
        displayLarge: GoogleFonts.outfit(fontSize: 32, fontWeight: FontWeight.bold, color: foreground),
        displayMedium: GoogleFonts.outfit(fontSize: 24, fontWeight: FontWeight.bold, color: foreground),
        bodyLarge: const TextStyle(fontSize: 16, color: foreground, height: 1.5),
        bodyMedium: const TextStyle(fontSize: 14, color: foreground, height: 1.5),
      ),
      useMaterial3: true,
      appBarTheme: const AppBarTheme(
        backgroundColor: Colors.transparent,
        elevation: 0,
        centerTitle: true,
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: biancaAccent,
          foregroundColor: foreground,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surface,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: BorderSide.none,
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: BorderSide.none,
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: biancaAccent, width: 1.5),
        ),
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      ),
    );
  }
}
