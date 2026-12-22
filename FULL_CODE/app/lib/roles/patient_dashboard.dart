// Patient role. Reads everything from SharedStore; the buttons only call SharedStore methods.
import 'package:flutter/material.dart';
import '../shared_store/models.dart';
import '../shared_store/shared_store.dart';
import 'format.dart';

class PatientDashboard extends StatelessWidget {
  final VoidCallback onSwitchRole;
  final SharedStore? store; // tests pass their own; the app uses the singleton
  const PatientDashboard({super.key, required this.onSwitchRole, this.store});

  @override
  Widget build(BuildContext context) {
    final s = store ?? SharedStore.maybeInstance;
    if (s == null) return const Center(child: Text('Shared data is not available.'));
    return ListenableBuilder(
      listenable: s,
      builder: (_, __) {
        final patients = s.demoPatients;
        final me = s.currentPatientId == null ? null : s.patient(s.currentPatientId!);
        return ListView(padding: const EdgeInsets.all(16), children: [
          RoleHeader(title: 'Patient · मरीज़', onSwitch: onSwitchRole),
          const SizedBox(height: 8),
          DropdownButtonFormField<String>(
            key: ValueKey('me-${s.currentPatientId}'),
            initialValue: me?.id,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'I am / मैं हूँ', border: OutlineInputBorder()),
            items: [for (final p in patients) DropdownMenuItem(value: p.id, child: Text('${p.name} · ${p.village}', overflow: TextOverflow.ellipsis))],
            onChanged: (v) => v == null ? null : s.selectPatient(v),
          ),
          if (me == null)
            const Padding(padding: EdgeInsets.all(24), child: Text('Please choose who you are.\nकृपया चुनें कि आप कौन हैं।', style: TextStyle(fontSize: 18)))
          else
            ..._body(context, s, me),
        ]);
      },
    );
  }

  List<Widget> _body(BuildContext context, SharedStore s, Patient me) {
    final asha = s.ashaOfPatient(me.id);
    final latest = s.latestVisit(me.id);
    final reqs = s.requestsOfPatient(me.id);
    return [
      const SizedBox(height: 12),
      Card(
        child: ListTile(
          leading: const Icon(Icons.health_and_safety, size: 34),
          title: Text('Your ASHA / आपकी आशा: ${asha?.name ?? '-'}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
          subtitle: Text(me.village, style: const TextStyle(fontSize: 16)),
        ),
      ),
      const SizedBox(height: 12),
      SizedBox(
        height: 64,
        child: FilledButton.icon(
          key: const Key('btn-request-visit'),
          onPressed: () => s.requestVisit(me.id),
          icon: const Icon(Icons.home_outlined, size: 28),
          label: const Text('Request ASHA visit\nआशा से मिलने का अनुरोध', textAlign: TextAlign.center, style: TextStyle(fontSize: 17)),
        ),
      ),
      const SizedBox(height: 10),
      SizedBox(
        height: 64,
        child: OutlinedButton.icon(
          key: const Key('btn-report-visited'),
          onPressed: () => s.reportVisited(me.id),
          icon: const Icon(Icons.check_circle_outline, size: 28),
          label: const Text('ASHA has visited me\nआशा मुझसे मिल चुकी हैं', textAlign: TextAlign.center, style: TextStyle(fontSize: 17)),
        ),
      ),
      const SizedBox(height: 16),
      const Text('Latest visit / पिछली भेंट', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
      Card(
        child: ListTile(
          key: const Key('latest-visit'),
          title: Text(_latestText(latest), style: const TextStyle(fontSize: 17)),
          subtitle: latest == null || latest.label.isEmpty ? null : Text(latest.label),
        ),
      ),
      const SizedBox(height: 12),
      const Text('My requests / मेरे अनुरोध', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
      if (reqs.isEmpty) const Padding(padding: EdgeInsets.all(8), child: Text('No requests yet.', style: TextStyle(fontSize: 16))),
      for (final r in reqs)
        Card(
          child: ListTile(
            leading: Icon(r.open ? Icons.hourglass_top : Icons.check_circle, color: r.open ? Colors.orange : Colors.green),
            title: Text(_reqTitle(r), style: const TextStyle(fontSize: 16)),
            subtitle: Text(_reqStatus(r), key: Key('req-status-${r.id}'), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
          ),
        ),
    ];
  }

  static String _latestText(Visit? v) {
    if (v == null) return 'No visit yet';
    if (v.isPending) return v.source == VisitSource.patientRequest ? 'Requested, waiting' : 'Visit planned, not done yet';
    return v.visitedAt == null ? 'ASHA visited earlier' : 'ASHA visited on ${fmtTime(v.visitedAt!)}';
  }

  static String _reqTitle(PatientRequest r) =>
      r.kind == RequestKind.requestVisit ? 'Asked for an ASHA visit · ${fmtTime(r.createdAt)}' : 'Told: ASHA has visited · ${fmtTime(r.createdAt)}';

  static String _reqStatus(PatientRequest r) {
    if (r.kind == RequestKind.requestVisit) {
      return r.open ? 'Requested, waiting' : 'ASHA visited on ${fmtTime(r.doneAt ?? r.createdAt)}';
    }
    return r.open ? 'Sent, waiting for the ASHA to mark it' : 'Confirmed: the ASHA has marked the visit';
  }
}
