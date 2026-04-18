import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../services/launcher_icon_bridge.dart';
import '../theme/app_theme.dart';

const _kLastAgentKey = 'last_agent';

enum AgentType { bianca, eric }

extension AgentTypeExtension on AgentType {
  String get name => this == AgentType.bianca ? 'BIANCA' : 'ERIC';
  Color get color => this == AgentType.bianca ? AppTheme.biancaAccent : AppTheme.ericAccent;
  String get subtitle => this == AgentType.bianca ? 'Emotional & Relationship' : 'Lessons & Practice';
}

class AgentNotifier extends Notifier<AgentType> {
  @override
  AgentType build() => AgentType.bianca;

  Future<void> hydrateFromDisk() async {
    final p = await SharedPreferences.getInstance();
    final s = p.getString(_kLastAgentKey);
    if (s == 'eric') {
      state = AgentType.eric;
      await LauncherIconBridge.setAgentAlias('eric');
    } else {
      state = AgentType.bianca;
      await LauncherIconBridge.setAgentAlias('bianca');
    }
  }

  void setAgent(AgentType agent) {
    if (state == agent) return;
    state = agent;
    _persist(agent);
  }

  void switchAgent() {
    setAgent(state == AgentType.bianca ? AgentType.eric : AgentType.bianca);
  }

  Future<void> _persist(AgentType agent) async {
    final p = await SharedPreferences.getInstance();
    await p.setString(_kLastAgentKey, agent == AgentType.eric ? 'eric' : 'bianca');
    await LauncherIconBridge.setAgentAlias(agent == AgentType.eric ? 'eric' : 'bianca');
  }
}

final currentAgentProvider = NotifierProvider<AgentNotifier, AgentType>(AgentNotifier.new);
