// Added to the TOP of the existing visit-list screen: messages from Admin and visits the patients asked for.
import 'package:flutter/material.dart';
import '../shared_store/shared_store.dart';
import 'format.dart';

class AshaExtras extends StatelessWidget {
  final String ashaId;
  final SharedStore? store;
  const AshaExtras({super.key, required this.ashaId, this.store});

  @override
  Widget build(BuildContext context) {
    final s = store ?? SharedStore.maybeInstance;
    if (s == null) return const SizedBox.shrink();
    return ListenableBuilder(
      listenable: s,
      builder: (_, __) {
        final msgs = s.messagesFor(ashaId);
        final unread = s.unreadCount(ashaId);
        final req = s.requestedVisitsFor(ashaId);
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Card(
            child: ExpansionTile(
              key: Key('msgs-tile-$ashaId'),
              leading: Badge(isLabelVisible: unread > 0, label: Text('$unread'), child: const Icon(Icons.mail_outline)),
              title: const Text('Messages from Admin'),
              subtitle: Text(msgs.isEmpty ? 'No messages' : '${msgs.length} message(s)${unread > 0 ? ' · $unread unread' : ''}'),
              onExpansionChanged: (open) {
                if (open) s.markMessagesRead(ashaId); // opening them marks them read; Admin then sees "Read"
              },
              children: [for (final m in msgs) ListTile(dense: true, title: Text(m.text), subtitle: Text(fmtTime(m.createdAt)))],
            ),
          ),
          if (req.isNotEmpty) ...[
            const Padding(padding: EdgeInsets.only(top: 8, bottom: 2), child: Text('Requested by patient', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16))),
            for (final v in req)
              Card(
                key: Key('req-visit-${v.id}'),
                color: Colors.blue.shade50,
                child: ListTile(
                  title: Text(s.patient(v.patientId)?.name ?? v.patientId),
                  subtitle: Text('Requested by patient · ${s.patient(v.patientId)?.village ?? ''} · ${fmtTime(v.createdAt)}'),
                  trailing: FilledButton(onPressed: () => s.markVisited(v.id), child: const Text('Mark visited')),
                ),
              ),
          ],
          const SizedBox(height: 4),
        ]);
      },
    );
  }
}
