// Admin role: aggregates and statuses only (never chat or protocol conversations). Reads SharedStore; messages go through it.
import 'package:flutter/material.dart';
import '../shared_store/models.dart';
import '../shared_store/shared_store.dart';
import 'format.dart';

class AdminDashboard extends StatelessWidget {
  final VoidCallback onSwitchRole;
  final SharedStore? store;
  const AdminDashboard({super.key, required this.onSwitchRole, this.store});

  @override
  Widget build(BuildContext context) {
    final s = store ?? SharedStore.maybeInstance;
    if (s == null) return const Center(child: Text('Shared data is not available.'));
    return ListenableBuilder(
      listenable: s,
      builder: (_, __) {
        final alerts = s.alerts;
        return ListView(padding: const EdgeInsets.all(16), children: [
          RoleHeader(title: 'Admin · एडमिन', onSwitch: onSwitchRole),
          const SizedBox(height: 8),
          const Text('Alerts / सूचनाएँ', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          if (alerts.isEmpty) const Padding(padding: EdgeInsets.all(8), child: Text('No new alerts.')),
          for (final a in alerts.take(8))
            Card(
              color: a.mismatch ? Colors.red.shade50 : Colors.blue.shade50,
              child: ListTile(
                dense: true,
                leading: Icon(a.mismatch ? Icons.warning_amber : Icons.notifications_active, color: a.mismatch ? Colors.red : Colors.blue),
                title: Text(a.text),
                subtitle: Text(fmtTime(a.at)),
              ),
            ),
          const SizedBox(height: 12),
          const Text('ASHA workers / आशा कार्यकर्ता', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          for (final a in s.ashas) _ashaCard(context, s, a),
        ]);
      },
    );
  }

  Widget _ashaCard(BuildContext context, SharedStore s, Asha a) {
    final st = s.statsFor(a.id);
    return Card(
      key: Key('asha-card-${a.id}'),
      child: ListTile(
        onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => AshaDetailScreen(ashaId: a.id, store: s))),
        title: Text('${a.name} · ${a.village}', style: const TextStyle(fontWeight: FontWeight.bold)),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 4),
          child: Wrap(spacing: 10, runSpacing: 2, children: [
            Text('Visited ${st.visited}', key: Key('visited-${a.id}')),
            Text('Pending ${st.pending}', key: Key('pending-${a.id}')),
            Text('Open requests ${st.openRequests}', key: Key('open-${a.id}')),
            Text('Patient-confirmed ${st.patientConfirmed}', key: Key('confirmed-${a.id}')),
            if (st.mismatches > 0)
              Text('Mismatch ${st.mismatches}', key: Key('mismatch-${a.id}'), style: const TextStyle(color: Colors.red, fontWeight: FontWeight.bold)),
            Text(st.lastActivity == null ? 'Last activity: none yet' : 'Last activity: ${fmtTime(st.lastActivity!)}', key: Key('last-${a.id}')),
          ]),
        ),
        trailing: s.unreadCount(a.id) > 0 ? const Icon(Icons.mark_email_unread, color: Colors.orange) : const Icon(Icons.chevron_right),
      ),
    );
  }
}

/// One ASHA's full visit list plus the message box.
class AshaDetailScreen extends StatefulWidget {
  final String ashaId;
  final SharedStore store;
  const AshaDetailScreen({super.key, required this.ashaId, required this.store});
  @override
  State<AshaDetailScreen> createState() => _AshaDetailScreenState();
}

class _AshaDetailScreenState extends State<AshaDetailScreen> {
  final ctl = TextEditingController(); // only the text being typed

  @override
  Widget build(BuildContext context) {
    final s = widget.store;
    return Scaffold(
      appBar: AppBar(title: Text(s.asha(widget.ashaId)?.name ?? 'ASHA')),
      body: ListenableBuilder(
        listenable: s,
        builder: (_, __) {
          final msgs = s.messagesFor(widget.ashaId);
          final visits = s.visitsOfAsha(widget.ashaId);
          return ListView(padding: const EdgeInsets.all(12), children: [
            const Text('Message to this ASHA (one-way)', style: TextStyle(fontWeight: FontWeight.bold)),
            Row(children: [
              Expanded(child: TextField(key: const Key('admin-msg-field'), controller: ctl, decoration: const InputDecoration(hintText: 'Type a message…'))),
              IconButton(
                key: const Key('admin-msg-send'),
                icon: const Icon(Icons.send),
                onPressed: () {
                  s.sendAdminMessage(widget.ashaId, ctl.text);
                  ctl.clear();
                },
              ),
            ]),
            for (final m in msgs)
              ListTile(
                dense: true,
                title: Text(m.text),
                subtitle: Text('${fmtTime(m.createdAt)} · ${m.unread ? 'Unread' : 'Read ${fmtTime(m.readAt!)}'}', key: Key('msg-state-${m.id}')),
                trailing: Icon(m.unread ? Icons.mark_email_unread : Icons.done_all, color: m.unread ? Colors.orange : Colors.green),
              ),
            const Divider(),
            Text('Visit list (${visits.length})', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
            for (final v in visits.take(120)) _visitTile(s, v),
          ]);
        },
      ),
    );
  }

  Widget _visitTile(SharedStore s, Visit v) {
    final p = s.patient(v.patientId);
    final mismatch = s.isMismatch(v);
    return Card(
      key: Key('visit-${v.id}'),
      color: mismatch ? Colors.red.shade50 : null,
      child: ListTile(
        dense: true,
        title: Text('${p?.name ?? v.patientId} · ${v.label}'),
        subtitle: Text(
            '${v.isPending ? 'Pending' : (v.visitedAt == null ? 'Visited' : 'Visited ${fmtTime(v.visitedAt!)}')}'
            ' · ${v.source == VisitSource.patientRequest ? 'Requested by patient' : 'Visit list'}'
            '${mismatch ? '\nPatient says visited, ASHA has not marked' : ''}'),
        trailing: v.patientConfirmed ? const Icon(Icons.verified, color: Colors.green, semanticLabel: 'Confirmed by patient') : null,
      ),
    );
  }
}
