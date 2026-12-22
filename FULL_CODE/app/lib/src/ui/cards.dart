import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../brain/sahayak_brain.dart';
import '../services/app_state.dart';
import 'common.dart';

class AnswerCards extends StatelessWidget {
  final ChatTurn turn;
  final AppState app;
  const AnswerCards({super.key, required this.turn, required this.app});
  @override
  Widget build(BuildContext context) {
    final r = turn.result;
    final ms = turn.totalMs == null ? '…' : (turn.totalMs! >= 1000 ? '${(turn.totalMs! / 1000).toStringAsFixed(1)} s' : '${turn.totalMs!.toStringAsFixed(0)} ms');
    if (turn.visit != null && r.type != 'danger') {
      return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        VisitCard(turn: turn, app: app),
        if (r.type == 'normal') NormalCard(turn: turn, app: app, ms: ms),
      ]);
    }
    return switch (r.type) {
      'danger' => DangerCard(turn: turn, app: app, ms: ms),
      'refused' => RefusedCard(turn: turn, app: app, ms: ms),
      'chat' || 'clarify' => ReplyBubble(text: r.reply, why: r.type == 'clarify' || r.guard.isNotEmpty ? r.why : const [], speak: app.voice.ttsReady ? () => app.voice.speak(r.reply) : null),
      _ => NormalCard(turn: turn, app: app, ms: ms),
    };
  }
}

class DangerCard extends StatelessWidget {
  final ChatTurn turn;
  final AppState app;
  final String ms;
  const DangerCard({super.key, required this.turn, required this.app, required this.ms});
  AnswerResult get r => turn.result;
  @override
  Widget build(BuildContext context) {
    final d = r.danger!;
    final signals = ((d['signals'] as List?) ?? const []).cast<String>();
    final facts = (d['facts'] as List).cast<String>();
    final secs = (d['sections'] as List).cast<String>();
    final steps = (d['steps'] as List).cast<String>();
    final aid = (d['first_aid'] as List).cast<String>();
    final dv = RegExp(r'[\u0900-\u097f]').hasMatch(r.reply);
    return Card(
      color: Colors.red.shade50,
      shape: RoundedRectangleBorder(side: BorderSide(color: Colors.red.shade700, width: 2), borderRadius: BorderRadius.circular(16)),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 12),
            decoration: BoxDecoration(color: Colors.red.shade700, borderRadius: BorderRadius.circular(10)),
            child: const Row(children: [
              Icon(Icons.warning_amber_rounded, color: Colors.white),
              SizedBox(width: 8),
              Expanded(
                  child: Text('REFER IMMEDIATELY\nturant refer karein',
                      style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 18))),
            ]),
          ),
          const SizedBox(height: 10),
          if (r.reply.isNotEmpty)
            Padding(padding: const EdgeInsets.only(bottom: 4), child: Text(r.reply, style: const TextStyle(fontSize: 16.5, height: 1.35, fontWeight: FontWeight.w500))),
          Text('Found by danger-sign rules, not AI', style: TextStyle(fontStyle: FontStyle.italic, color: Colors.red.shade900, fontSize: 13)),
          const SizedBox(height: 6),
          Text.rich(TextSpan(style: const TextStyle(fontSize: 13), children: [
            const TextSpan(text: 'Why this was flagged: ', style: TextStyle(fontWeight: FontWeight.bold)),
            TextSpan(
                text: '${signals.isEmpty ? 'danger-sign rule' : signals.map((e) => '"$e"').join(' + ')} found in your message'
                    '${RegExp(r'kisi ne|suna|bataya|heard|told|phone').hasMatch(r.normalised) ? ' (reported by someone else: counted as present)' : ''}'
                    ' → ${secs.join(', ')} · ${(app.brain.sections[secs.first]?['group'] ?? '')}'),
          ])),
          const SizedBox(height: 10),
          Row(children: [
            Expanded(
                child: FilledButton.icon(
                    style: FilledButton.styleFrom(backgroundColor: Colors.red.shade700),
                    onPressed: () => callNumber(context, '108'),
                    icon: const Icon(Icons.call),
                    label: const Text('Call 108'))),
            const SizedBox(width: 8),
            Expanded(
                child: FilledButton.icon(
                    style: FilledButton.styleFrom(backgroundColor: Colors.red.shade900),
                    onPressed: () => callNumber(context, '102'),
                    icon: const Icon(Icons.call),
                    label: const Text('Call 102'))),
          ]),
          const SizedBox(height: 10),
          Text(dv ? 'तुरंत क्या करें' : (r.lang == 'hi' ? 'Turant kya karein' : 'What to do now'), style: const TextStyle(fontWeight: FontWeight.bold)),
          for (var i = 0; i < steps.length; i++) Padding(padding: const EdgeInsets.only(top: 4), child: Text('${i + 1}. ${steps[i]}')),
          if (aid.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(dv ? 'गाड़ी का इंतज़ार करते समय' : (r.lang == 'hi' ? 'Gaadi ka intezaar karte waqt' : 'While arranging transport'), style: const TextStyle(fontWeight: FontWeight.bold)),
            for (final a in aid) Padding(padding: const EdgeInsets.only(top: 4), child: Text('• $a', style: const TextStyle(fontSize: 13))),
          ],
          const SizedBox(height: 10),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(10), border: Border.all(color: Colors.red.shade100)),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                const Icon(Icons.menu_book, size: 16),
                const SizedBox(width: 6),
                Text('Protocol source', style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey.shade800, fontSize: 13)),
              ]),
              for (var i = 0; i < facts.length; i++)
                Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text.rich(TextSpan(style: const TextStyle(fontSize: 12.5), children: [
                      TextSpan(text: '${secs[i]}: ', style: const TextStyle(fontWeight: FontWeight.bold)),
                      TextSpan(text: facts[i]),
                    ]))),
            ]),
          ),
          const SizedBox(height: 8),
          Row(children: [
            const Icon(Icons.cloud_queue, size: 16),
            const SizedBox(width: 4),
            Expanded(child: Text('Referral saved to the sync queue · $ms', style: const TextStyle(fontSize: 12))),
          ]),
          const SizedBox(height: 6),
          Row(children: [
            Expanded(
                child: OutlinedButton.icon(
                    onPressed: () => showDialog(
                        context: context,
                        builder: (_) => AlertDialog(
                              title: const Text('Referral slip'),
                              content: SingleChildScrollView(child: SelectableText(app.referralSlip(r, turn.question), style: const TextStyle(fontSize: 13))),
                              actions: [
                                TextButton(
                                    onPressed: () {
                                      Clipboard.setData(ClipboardData(text: app.referralSlip(r, turn.question)));
                                      Navigator.pop(context);
                                      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Slip copied: paste it into a message or show it at the facility')));
                                    },
                                    child: const Text('Copy')),
                                TextButton(onPressed: () => Navigator.pop(context), child: const Text('Close')),
                              ],
                            )),
                    icon: const Icon(Icons.description_outlined, size: 18),
                    label: const Text('Referral slip'))),
          ]),
          const SizedBox(height: 6),
          const Text('What did you do? (advice to a trained worker, you decide)', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
          Wrap(spacing: 6, children: [
            for (final e in const [('referred', 'Referred'), ('already', 'Already referred'), ('disagree', 'I disagree')])
              ChoiceChip(
                label: Text(e.$2),
                selected: turn.decision == e.$1,
                onSelected: (_) async {
                  if (e.$1 != 'disagree') return app.referralDecision(turn, e.$1);
                  final c = TextEditingController();
                  final reason = await showDialog<String>(
                      context: context,
                      builder: (_) => AlertDialog(
                            title: const Text('Why do you disagree?'),
                            content: TextField(controller: c, autofocus: true, decoration: const InputDecoration(hintText: 'A short reason (logged and synced)')),
                            actions: [
                              TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
                              TextButton(onPressed: () => Navigator.pop(context, c.text.trim()), child: const Text('Save')),
                            ],
                          ));
                  if (reason != null && reason.length >= 3) await app.referralDecision(turn, 'disagree', reason: reason);
                },
              ),
          ]),
          if (turn.decision != null) const Text('Saved in the sync queue (never deleted).', style: TextStyle(fontSize: 11, fontStyle: FontStyle.italic)),
          WhyPanel(why: [...r.why, 'protocol version ${turn.protocol}']),
        ]),
      ),
    );
  }
}

class RefusedCard extends StatelessWidget {
  final ChatTurn turn;
  final AppState app;
  final String ms;
  const RefusedCard({super.key, required this.turn, required this.app, required this.ms});
  AnswerResult get r => turn.result;
  @override
  Widget build(BuildContext context) => Card(
        color: Colors.amber.shade50,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Row(children: [
              Icon(Icons.block, color: Color(0xFF8D6E00)),
              SizedBox(width: 8),
              Text('Outside protocol book', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 17)),
            ]),
            const SizedBox(height: 8),
            Text(r.reply, style: const TextStyle(fontSize: 15)),
            const SizedBox(height: 6),
            WhyPanel(why: [...r.why, 'protocol version ${turn.protocol}']),
            const SizedBox(height: 8),
            OutlinedButton.icon(
                onPressed: () => callNumber(context, '104'),
                icon: const Icon(Icons.call),
                label: const Text('Call ANM / health helpline')),
            Text(ms, style: const TextStyle(fontSize: 12)),
            FeedbackRow(turn: turn, app: app),
          ]),
        ),
      );
}

class NormalCard extends StatelessWidget {
  final ChatTurn turn;
  final AppState app;
  final String ms;
  const NormalCard({super.key, required this.turn, required this.app, required this.ms});
  @override
  Widget build(BuildContext context) {
    final r = turn.result;
    final card = r.card!;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(Icons.check_circle, color: Colors.green.shade700, size: 18),
            const SizedBox(width: 6),
            Text(r.replyKind == 'overview' ? 'Danger signs listed from the protocol (not about one patient)' : 'No danger sign found', style: TextStyle(color: Colors.green.shade800, fontWeight: FontWeight.w600)),
            const Spacer(),
            if (app.voice.ttsReady)
              IconButton(
                  visualDensity: VisualDensity.compact,
                  icon: const Icon(Icons.volume_up),
                  tooltip: 'Read aloud',
                  onPressed: () => app.voice.speak(turn.shown ?? r.answerText)),
          ]),
          const SizedBox(height: 6),
          if (turn.shown == null)
            const Row(children: [SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)), SizedBox(width: 8), Text('Sahayak is writing…')])
          else
            Text(turn.shown!, style: const TextStyle(fontSize: 16, height: 1.35)),
          Text(
              turn.llmRunning
                  ? 'On-device AI is writing…'
                  : r.replyKind == 'overview'
                      ? 'Built from the protocol section titles (fixed text, not AI)'
                  : (!turn.usedAi && r.replyKind == 'hi')
                      ? 'Hinglish reply written by us from the protocol section below (fixed text, not AI)'
                      : turn.usedAi
                      ? 'Written by on-device AI (experimental, ${(turn.llmMs! / 1000).toStringAsFixed(1)} s) – always check the source below'
                      : !app.aiReplies
                          ? 'Answer from protocol (AI replies are off – switch on in the Sync tab)'
                          : !app.llm.ready
                              ? 'Answer from protocol (lite mode: model not loaded)'
                              : 'Answer from protocol (the AI reply failed the safety checks)',
              style: const TextStyle(fontSize: 11, fontStyle: FontStyle.italic)),
          const SizedBox(height: 10),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Theme.of(context).colorScheme.surfaceContainerHighest, borderRadius: BorderRadius.circular(10)),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                const Icon(Icons.menu_book, size: 16),
                const SizedBox(width: 6),
                Expanded(child: Text('${card['section_id']} · ${card['title']}', style: const TextStyle(fontWeight: FontWeight.bold))),
              ]),
              const SizedBox(height: 4),
              Text('${card['snippet']}', style: const TextStyle(fontSize: 13)),
              ExpansionTile(
                tilePadding: EdgeInsets.zero,
                dense: true,
                title: const Text('Open full section', style: TextStyle(fontSize: 13)),
                children: [
                  for (final l in (card['lines'] as List))
                    Padding(padding: const EdgeInsets.only(bottom: 3), child: Align(alignment: Alignment.centerLeft, child: Text('$l', style: const TextStyle(fontSize: 13))))
                ],
              ),
            ]),
          ),
          const SizedBox(height: 6),
          Text('Source: ${r.citedSectionIds.join(', ')} · ${turn.protocol} · $ms', style: const TextStyle(fontSize: 12)),
          const Text('Helps you follow the protocol. Not a diagnosis. The Medical Officer decides treatment.', style: TextStyle(fontSize: 11, fontStyle: FontStyle.italic)),
          FeedbackRow(turn: turn, app: app),
          WhyPanel(why: [...r.why, 'protocol version ${turn.protocol}', if (turn.usedAi) 'mode: on-device AI wrote the words, protocol text supplied the facts' else 'mode: protocol answer (fixed text from the section)']),
        ]),
      ),
    );
  }
}


class ReplyBubble extends StatelessWidget {
  final String text;
  final List<String> why;
  final VoidCallback? speak;
  const ReplyBubble({super.key, required this.text, this.speak, this.why = const []});
  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Expanded(child: Text(text, style: const TextStyle(fontSize: 16, height: 1.35))),
              if (speak != null) IconButton(visualDensity: VisualDensity.compact, icon: const Icon(Icons.volume_up), onPressed: speak),
            ]),
            WhyPanel(why: why),
          ]),
        ),
      );
}


/// "Why this reply?": the decision trace (intent, rule or section, what was ignored). Everything is decided by code, so it can be shown.
class WhyPanel extends StatelessWidget {
  final List<String> why;
  const WhyPanel({super.key, required this.why});
  @override
  Widget build(BuildContext context) => why.isEmpty
      ? const SizedBox.shrink()
      : Theme(
          data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
          child: ExpansionTile(
            tilePadding: EdgeInsets.zero,
            childrenPadding: EdgeInsets.zero,
            dense: true,
            visualDensity: VisualDensity.compact,
            title: const Text('Why this reply?', style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600)),
            children: [
              for (final w in why) Align(alignment: Alignment.centerLeft, child: Padding(padding: const EdgeInsets.only(bottom: 3), child: Text('• $w', style: const TextStyle(fontSize: 12)))),
            ],
          ),
        );
}


/// Helpful / not helpful: stored on the phone and synced as an event.
class FeedbackRow extends StatelessWidget {
  final ChatTurn turn;
  final AppState app;
  const FeedbackRow({super.key, required this.turn, required this.app});
  @override
  Widget build(BuildContext context) => Row(children: [
        const Text('Was this helpful?', style: TextStyle(fontSize: 12)),
        IconButton(
            visualDensity: VisualDensity.compact,
            tooltip: 'Helpful',
            icon: Icon(turn.feedback == 'helpful' ? Icons.thumb_up : Icons.thumb_up_outlined, size: 18),
            onPressed: turn.feedback == null ? () => app.giveFeedback(turn, true) : null),
        IconButton(
            visualDensity: VisualDensity.compact,
            tooltip: 'Not helpful',
            icon: Icon(turn.feedback == 'not_helpful' ? Icons.thumb_down : Icons.thumb_down_outlined, size: 18),
            onPressed: turn.feedback == null ? () => app.giveFeedback(turn, false) : null),
      ]);
}

/// Rows from the visit-list rule engine inside the chat (names, dates, counts: no AI).
class VisitCard extends StatelessWidget {
  final ChatTurn turn;
  final AppState app;
  const VisitCard({super.key, required this.turn, required this.app});
  @override
  Widget build(BuildContext context) {
    final v = turn.visit!;
    return Card(
      color: Colors.teal.shade50,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Row(children: [Icon(Icons.event_note, size: 18), SizedBox(width: 6), Text('From the visit list', style: TextStyle(fontWeight: FontWeight.bold))]),
          const SizedBox(height: 6),
          Text(v.title, style: const TextStyle(fontWeight: FontWeight.w600)),
          const SizedBox(height: 6),
          for (final r in v.rows) Padding(padding: const EdgeInsets.only(bottom: 6), child: Text('• $r', style: const TextStyle(fontSize: 13.5))),
          Text('${v.note} · protocol ${turn.protocol}', style: const TextStyle(fontSize: 11, fontStyle: FontStyle.italic)),
          FeedbackRow(turn: turn, app: app),
        ]),
      ),
    );
  }
}
