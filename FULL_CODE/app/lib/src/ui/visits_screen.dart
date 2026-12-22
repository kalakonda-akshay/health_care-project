import 'package:flutter/material.dart';
import '../services/app_state.dart';
import '../services/visit_store.dart';
import '../../roles/asha_extras.dart';
import '../../roles/visit_adapter.dart';
import 'common.dart';

class VisitsScreen extends StatefulWidget {
  final AppState app;
  const VisitsScreen({super.key, required this.app});
  @override
  State<VisitsScreen> createState() => _VisitsScreenState();
}

class _VisitsScreenState extends State<VisitsScreen> {
  String? village; // null = all villages of the chosen ASHA
  bool everyone = false; // show every ASHA in the block

  @override
  Widget build(BuildContext context) {
    final vs = widget.app.visits;
    return ListenableBuilder(
      listenable: vs,
      builder: (_, __) {
        var list = everyone ? vs.allOpen : vs.forAsha();
        final villages = {for (final v in list) v.village}.toList()..sort();
        if (village != null) list = list.where((v) => v.village == village).toList();
        list.sort((a, b) {
          final c = a.priority.compareTo(b.priority);
          return c != 0 ? c : a.dueDate.compareTo(b.dueDate);
        });
        return Column(children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 0),
            child: Row(children: [
              Expanded(
                child: DropdownButtonFormField<String>(
                  initialValue: vs.ashaId,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'ASHA', border: OutlineInputBorder(), isDense: true),
                  items: [
                    for (final a in vs.ashas)
                      DropdownMenuItem(value: a['asha_id'] as String, child: Text('${a['name']}', overflow: TextOverflow.ellipsis))
                  ],
                  onChanged: (v) => setState(() {
                    vs.setAsha(v!);
                    village = null;
                  }),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: DropdownButtonFormField<String?>(
                  key: ValueKey('$village${vs.ashaId}$everyone'),
                  initialValue: village,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Village', border: OutlineInputBorder(), isDense: true),
                  items: [
                    const DropdownMenuItem(value: null, child: Text('All villages')),
                    for (final v in villages) DropdownMenuItem(value: v, child: Text(v, overflow: TextOverflow.ellipsis))
                  ],
                  onChanged: (v) => setState(() => village = v),
                ),
              ),
            ]),
          ),
          SwitchListTile(
              dense: true,
              title: const Text('Show all ASHAs in the block'),
              value: everyone,
              onChanged: (v) => setState(() {
                    everyone = v;
                    village = null;
                  })),
          Expanded(
            child: ListView(padding: const EdgeInsets.symmetric(horizontal: 12), children: [
              AshaExtras(ashaId: vs.ashaId),
              for (final p in [1, 2, 3]) ...[
                Padding(
                  padding: const EdgeInsets.only(top: 12, bottom: 4),
                  child: Row(children: [
                    PriorityDot(p),
                    const SizedBox(width: 8),
                    Text('Priority $p · ${list.where((v) => v.priority == p).length}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                  ]),
                ),
                for (final v in list.where((v) => v.priority == p)) _row(context, vs, v),
              ],
              const SizedBox(height: 16),
            ]),
          ),
        ]);
      },
    );
  }

  Widget _row(BuildContext context, VisitStore vs, VisitItem v) {
    final sc = switch (v.status) {
      'overdue' => Colors.red.shade700,
      'due_today' => Colors.orange.shade800,
      _ => Colors.blueGrey,
    };
    return Card(
      margin: const EdgeInsets.symmetric(vertical: 3),
      child: ListTile(
        title: Text('${v.name} · ${v.age}'),
        subtitle: Text('${v.reason}${v.risk.isNotEmpty ? '\nRisk: ${v.risk}' : ''}\n${v.village} · due ${v.dueDate}'),
        isThreeLine: true,
        trailing: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.end, children: [
          Text(v.item, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12)),
          Text(statusLabel(v.status), style: TextStyle(color: sc, fontSize: 12, fontWeight: FontWeight.w600)),
        ]),
        onTap: () => _confirm(context, vs, v),
      ),
    );
  }

  void _confirm(BuildContext context, VisitStore vs, VisitItem v) => showDialog(
        context: context,
        builder: (c) => AlertDialog(
          title: Text(v.name),
          content: Text('${v.item}\n${v.reason}\n\nMark this visit as done? It is saved to the sync queue.'),
          actions: [
            TextButton(onPressed: () => Navigator.pop(c), child: const Text('Cancel')),
            FilledButton(
                onPressed: () {
                  vs.markDone(v);
                  shareVisitDone(v);
                  Navigator.pop(c);
                },
                child: const Text('Mark done')),
          ],
        ),
      );
}
