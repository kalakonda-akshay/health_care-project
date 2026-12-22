import 'package:flutter/material.dart';
import '../services/app_state.dart';
import 'cards.dart';
import 'sample_cases.dart';

class AskScreen extends StatefulWidget {
  final AppState app;
  const AskScreen({super.key, required this.app});
  @override
  State<AskScreen> createState() => AskScreenState();
}

class AskScreenState extends State<AskScreen> {
  final ctl = TextEditingController();
  final scroll = ScrollController();

  @override
  void initState() {
    super.initState();
    ctl.text = widget.app.draft; // a half-typed question survives Android killing the app
    ctl.addListener(() => widget.app.setDraft(ctl.text));
  }

  Future<void> submit(String q) async {
    if (q.trim().isEmpty) return;
    ctl.clear();
    FocusManager.instance.primaryFocus?.unfocus();
    final f = widget.app.ask(q);
    _toEnd();
    await f;
    _toEnd();
  }

  void _toEnd() => WidgetsBinding.instance.addPostFrameCallback((_) {
        if (scroll.hasClients) {
          scroll.animateTo(scroll.position.maxScrollExtent, duration: const Duration(milliseconds: 200), curve: Curves.easeOut);
        }
      });

  @override
  Widget build(BuildContext context) {
    final app = widget.app;
    return ListenableBuilder(
      listenable: Listenable.merge([app, app.voice]),
      builder: (_, __) => Column(children: [
        if (app.chat.isNotEmpty)
          Align(
            alignment: Alignment.centerRight,
            child: TextButton.icon(onPressed: app.newChat, icon: const Icon(Icons.add_comment_outlined, size: 18), label: const Text('New chat')),
          ),
        Expanded(
          child: app.chat.isEmpty
              ? const Center(
                  child: Padding(
                      padding: EdgeInsets.all(24),
                      child: Text('Ask a question in Hindi, Hinglish or English.\nExample: "3rd ANC kab hota hai?" then "aur 4th?"',
                          textAlign: TextAlign.center)))
              : ListView.builder(
                  controller: scroll,
                  padding: const EdgeInsets.all(12),
                  itemCount: app.chat.length,
                  itemBuilder: (_, i) {
                    final t = app.chat[i];
                    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                      Align(
                        alignment: Alignment.centerRight,
                        child: Container(
                          margin: const EdgeInsets.only(left: 48, bottom: 6, top: 6),
                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                          decoration: BoxDecoration(color: Theme.of(context).colorScheme.primaryContainer, borderRadius: BorderRadius.circular(14)),
                          child: Text(t.question),
                        ),
                      ),
                      AnswerCards(turn: t, app: app),
                    ]);
                  }),
        ),
        if (!app.voice.sttReady && app.voice.sttMessage.contains('not available'))
          Padding(padding: const EdgeInsets.symmetric(horizontal: 12), child: Text(app.voice.sttMessage, style: const TextStyle(fontSize: 12))),
        if (app.voice.sttReady)
          const Padding(
              padding: EdgeInsets.symmetric(horizontal: 14),
              child: Align(alignment: Alignment.centerLeft, child: Text('Voice is processed on this phone and the audio is never saved.', style: TextStyle(fontSize: 11)))),
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 4, 12, 8),
          child: Row(children: [
            IconButton(
              tooltip: 'Attach case sheet',
              icon: const Icon(Icons.photo_camera_outlined),
              onPressed: () async {
                final d = await pickSampleCase(context);
                if (d != null) submit(d);
              },
            ),
            Expanded(
              child: TextField(
                controller: ctl,
                minLines: 1,
                maxLines: 3,
                textInputAction: TextInputAction.send,
                onSubmitted: submit,
                decoration: InputDecoration(
                  hintText: app.voice.listening ? 'Listening…' : (app.voice.micError.isNotEmpty ? app.voice.micError : 'Ask Sahayak…'),
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(24)),
                  suffixIcon: app.voice.sttReady
                      ? IconButton(
                          icon: Icon(app.voice.listening ? Icons.stop_circle : Icons.mic, color: app.voice.listening ? Colors.red : null),
                          onPressed: () => app.voice.listening
                              ? app.voice.stopListening()
                              : app.voice.listen((t, fin) {
                                  ctl.text = t; // spoken words go into the box; she presses send herself
                                }))
                      : null,
                ),
              ),
            ),
            const SizedBox(width: 8),
            IconButton.filled(onPressed: () => submit(ctl.text), icon: const Icon(Icons.send)),
          ]),
        ),
      ]),
    );
  }
}
