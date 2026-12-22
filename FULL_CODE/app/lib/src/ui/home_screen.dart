import 'package:flutter/material.dart';
import '../services/app_state.dart';
import 'common.dart';

class HomeScreen extends StatefulWidget {
  final AppState app;
  final void Function([String?]) onAsk;
  final void Function(int) onTab;
  const HomeScreen({super.key, required this.app, required this.onAsk, required this.onTab});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final ctl = TextEditingController();

  @override
  Widget build(BuildContext context) {
    final app = widget.app;
    return ListenableBuilder(
      listenable: Listenable.merge([app.visits, app.queue, app.llm, app.voice]),
      builder: (_, __) {
        final c = app.visits.counts();
        final top = app.visits.topFirst();
        return ListView(padding: const EdgeInsets.all(16), children: [
          const Row(children: [
            Text('सहायक Sahayak', style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
            Spacer(),
            OfflineBadge(),
          ]),
          const SizedBox(height: 4),
          Text('${app.visits.ashaName} · ${app.visits.villages}', style: const TextStyle(fontSize: 16)),
          Text('Today: ${app.visits.today}', style: const TextStyle(fontSize: 12)),
          const SizedBox(height: 14),
          TextField(
            controller: ctl,
            textInputAction: TextInputAction.search,
            onSubmitted: (q) {
              ctl.clear();
              widget.onAsk(q);
            },
            decoration: InputDecoration(
              hintText: 'Ask Sahayak a question…',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(28)),
              prefixIcon: const Icon(Icons.search),
              suffixIcon: IconButton(
                icon: Icon(Icons.mic, color: app.voice.sttReady ? null : Colors.grey),
                tooltip: app.voice.sttReady ? 'Speak (offline)' : 'Voice input not available on this phone',
                onPressed: () {
                  if (!app.voice.sttReady) {
                    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(app.voice.sttMessage)));
                  } else {
                    widget.onAsk();
                  }
                },
              ),
            ),
          ),
          const SizedBox(height: 16),
          const Text("Today's visits", style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
          const SizedBox(height: 8),
          Row(children: [
            for (final p in [1, 2, 3])
              Expanded(
                child: Card(
                  color: priorityColors[p]!.withValues(alpha: 0.10),
                  child: InkWell(
                    onTap: () => widget.onTab(2),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      child: Column(children: [
                        Text('${c[p]}', style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold, color: priorityColors[p])),
                        Text('Priority $p', style: const TextStyle(fontSize: 12)),
                      ]),
                    ),
                  ),
                ),
              ),
          ]),
          const SizedBox(height: 8),
          const Text('Visit first', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
          for (final v in top)
            Card(
              child: ListTile(
                leading: PriorityDot(v.priority),
                title: Text(v.name),
                subtitle: Text('${v.reason}\n${v.item} · ${statusLabel(v.status)} · ${v.village}'),
                isThreeLine: true,
              ),
            ),
          const SizedBox(height: 8),
          Card(
            child: ListTile(
              leading: const Icon(Icons.sync),
              title: Text('${app.queue.pending} item(s) waiting to sync'),
              subtitle: Text(app.llm.ready ? 'On-device AI ready' : 'Protocol-card (lite) mode: ${app.llm.status}'),
              onTap: () => widget.onTab(3),
            ),
          ),
          const SizedBox(height: 16),
          const Text('Created by Akshay', textAlign: TextAlign.center, style: TextStyle(fontSize: 12, color: Colors.black54)),
        ]);
      },
    );
  }
}
