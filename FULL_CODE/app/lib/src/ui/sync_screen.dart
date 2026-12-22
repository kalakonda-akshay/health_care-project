import 'dart:io' show ProcessInfo;
import 'package:flutter/material.dart';
import '../services/app_state.dart';
import '../services/llm_service.dart';

String _mb(int b) => b <= 0 ? 'unknown' : '${(b / 1048576).toStringAsFixed(0)} MB';

class SyncScreen extends StatelessWidget {
  final AppState app;
  const SyncScreen({super.key, required this.app});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: Listenable.merge([app, app.queue, app.llm, app.voice]),
        builder: (_, __) {
          final med = app.medianMs;
          final pct = (!app.llm.ready && app.llm.status == 'preparing' && app.llmPercent > 0) ? ' ${app.llmPercent}%' : '';
          return ListView(padding: const EdgeInsets.all(16), children: [
            const Text('Sync queue', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            const Text(
                'Referrals and visit updates are kept on this phone and sent when a connection exists. Sync here is simulated (no server in this prototype).',
                style: TextStyle(fontSize: 12)),
            const SizedBox(height: 8),
            FilledButton.icon(
              onPressed: app.queue.pending == 0
                  ? null
                  : () async {
                      final n = await app.queue.syncNow();
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Simulated sync: $n item(s) marked sent')));
                      }
                    },
              icon: const Icon(Icons.cloud_upload),
              label: Text('Sync now (${app.queue.pending} queued)'),
            ),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              dense: true,
              title: const Text('Simulate a bad network'),
              subtitle: const Text('The first two delivery attempts of each item fail and are retried after 5 s, 10 s. Nothing is lost or duplicated.'),
              value: app.queue.flaky,
              onChanged: app.queue.setFlaky,
            ),
            if (app.queue.items.isEmpty) const Padding(padding: EdgeInsets.all(16), child: Text('Nothing in the queue yet.')),
            for (final i in app.queue.items)
              Card(
                child: ListTile(
                  leading: Icon(
                      switch (i.kind) { 'referral' => Icons.local_hospital, 'referral_action' => Icons.fact_check, 'feedback' => Icons.thumbs_up_down, _ => Icons.task_alt },
                      color: i.kind == 'referral' ? Colors.red : Colors.teal),
                  title: Text(i.title),
                  subtitle: Text('${i.detail}\nid ${i.id}${i.attempts > 0 ? ' · attempts ${i.attempts}' : ''}', maxLines: 4, overflow: TextOverflow.ellipsis),
                  trailing: Chip(
                      label: Text(i.status),
                      backgroundColor: i.status == 'sent' ? Colors.green.shade100 : Colors.orange.shade100,
                      visualDensity: VisualDensity.compact),
                ),
              ),
            const Divider(height: 32),
            const Text('Device & proof', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            _kv('Model', kModelName),
            _kv('Model status', app.llm.ready ? 'Loaded' : (app.llm.error != null ? 'Error' : (app.llm.status == 'preparing' ? 'Loading…$pct' : 'Not loaded'))),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('AI-written replies (experimental)'),
              subtitle: const Text('Off = clean answer copied from the protocol (recommended). On = the small on-device model rewrites it; it can state wrong facts, so check the source card.'),
              value: app.aiReplies,
              onChanged: app.llm.ready ? (v) => app.setAiReplies(v) : null,
            ),
            _kv('AI replies shown / rejected', '${app.llm.accepted} / ${app.llm.rejected}'),
            _kv('AI time per reply (median)', app.medianLlmMs == null ? 'no AI replies yet' : '${(app.medianLlmMs! / 1000).toStringAsFixed(1)} s'),
            _kv('Model size on disk', _mb(app.llm.modelBytes)),
            _kv('Time per answer (median)', med == null ? 'no answers yet' : '${med.toStringAsFixed(0)} ms (${app.latenciesMs.length} answers)'),
            _kv('Works offline', 'Yes: rules, retrieval, visit list and referral slips run on this phone with no network call. Only the (simulated) sync would need one.'),
            _kv('Protocol version', '${app.protocolVersion} (${app.brain.sectionList.length} sections of the 9 documents)'),
            _kv('Time per answer (p90)', app.p90Ms == null ? 'no answers yet' : '${app.p90Ms!.toStringAsFixed(0)} ms'),
            _kv('Memory now / peak', '${(ProcessInfo.currentRss / 1048576).toStringAsFixed(0)} MB / ${(ProcessInfo.maxRss / 1048576).toStringAsFixed(0)} MB (this app, measured on this phone)'),
            _kv('Sync queue', '${app.queue.pending} waiting · ${app.queue.items.length} events kept (append-only)'),
            _kv('Voice input (offline)', app.voice.sttMessage),
            _kv('Voice output (Hindi, offline)', app.voice.ttsReady ? 'available' : 'not available (button hidden)'),
            if (app.llm.error != null) _kv('Model note', app.llm.error!),
          ]);
        },
      );

  Widget _kv(String k, String v) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          SizedBox(width: 150, child: Text(k, style: const TextStyle(fontWeight: FontWeight.w600))),
          Expanded(child: Text(v)),
        ]),
      );
}
