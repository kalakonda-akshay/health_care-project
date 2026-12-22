import 'package:flutter/material.dart';
import 'roles/role_gate.dart';
import 'roles/visit_adapter.dart';
import 'src/services/app_state.dart';
import 'src/ui/ask_screen.dart';
import 'src/ui/home_screen.dart';
import 'src/ui/sync_screen.dart';
import 'src/ui/visits_screen.dart';

void main() => runApp(const SahayakApp());

class SahayakApp extends StatelessWidget {
  const SahayakApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Sahayak',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(useMaterial3: true, colorSchemeSeed: const Color(0xFF0B7A75)),
        home: const Boot(),
      );
}

/// "Preparing offline brain…" screen: loads the bundled data, then copies/loads the bundled model.
class Boot extends StatefulWidget {
  const Boot({super.key});
  @override
  State<Boot> createState() => _BootState();
}

class _BootState extends State<Boot> {
  final app = AppState();
  bool coreReady = false;
  String? fatal;

  @override
  void initState() {
    super.initState();
    _start();
  }

  Future<void> _start() async {
    try {
      await app.loadCore();
      try {
        await bootstrapSharedStore(app.visits); // role dashboards; if it fails the ASHA app still works
      } catch (_) {}
      setState(() => coreReady = true);
      app.loadBrainModel(); // background; the app works in lite mode meanwhile
    } catch (e) {
      setState(() => fatal = '$e');
    }
  }

  @override
  Widget build(BuildContext context) {
    if (fatal != null) {
      return Scaffold(body: Center(child: Padding(padding: const EdgeInsets.all(24), child: Text('Could not start: $fatal'))));
    }
    if (!coreReady) {
      return const Scaffold(
          body: Center(
              child: Column(mainAxisSize: MainAxisSize.min, children: [
        CircularProgressIndicator(),
        SizedBox(height: 16),
        Text('Preparing offline brain…'),
      ])));
    }
    return RoleGate(ashaBuilder: (switchRole) => Shell(app: app, onSwitchRole: switchRole));
  }
}

class Shell extends StatefulWidget {
  final AppState app;
  final VoidCallback? onSwitchRole;
  const Shell({super.key, required this.app, this.onSwitchRole});
  @override
  State<Shell> createState() => _ShellState();
}

class _ShellState extends State<Shell> {
  int tab = 0;
  final askKey = GlobalKey<AskScreenState>();

  void goAsk([String? q]) {
    setState(() => tab = 1);
    if (q != null && q.trim().isNotEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) => askKey.currentState?.submit(q));
    }
  }

  @override
  Widget build(BuildContext context) {
    final app = widget.app;
    final pages = [
      HomeScreen(app: app, onAsk: goAsk, onTab: (i) => setState(() => tab = i)),
      AskScreen(key: askKey, app: app),
      VisitsScreen(app: app),
      SyncScreen(app: app),
    ];
    return Scaffold(
      body: SafeArea(child: IndexedStack(index: tab, children: pages)),
      bottomNavigationBar: ListenableBuilder(
        listenable: app.queue,
        builder: (_, __) => NavigationBar(
          selectedIndex: tab,
          onDestinationSelected: (i) => i == 4 ? widget.onSwitchRole?.call() : setState(() => tab = i),
          destinations: [
            const NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home), label: 'Home'),
            const NavigationDestination(icon: Icon(Icons.chat_bubble_outline), selectedIcon: Icon(Icons.chat_bubble), label: 'Ask'),
            const NavigationDestination(icon: Icon(Icons.checklist_outlined), selectedIcon: Icon(Icons.checklist), label: 'Visit list'),
            NavigationDestination(
                icon: Badge(isLabelVisible: app.queue.pending > 0, label: Text('${app.queue.pending}'), child: const Icon(Icons.sync)),
                label: 'Sync'),
            const NavigationDestination(icon: Icon(Icons.swap_horiz), label: 'Switch role'),
          ],
        ),
      ),
    );
  }
}
