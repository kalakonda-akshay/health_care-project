// Voice, OFFLINE ONLY. Pattern inspired by skmdroid/airgap's voice_service.dart (init in try/catch, listen options,
// graceful degradation); everything else is our own. Speech-to-text is forced on-device (never an online recogniser).
// If the phone has no offline recogniser / Hindi voice, the mic or speaker button is simply hidden or disabled.
import 'package:flutter/foundation.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:speech_to_text/speech_to_text.dart';

class VoiceService extends ChangeNotifier {
  final SpeechToText _stt = SpeechToText();
  final FlutterTts _tts = FlutterTts();
  bool sttReady = false;
  bool ttsReady = false;
  bool listening = false;
  bool speaking = false;
  String sttMessage = 'Voice input not checked yet';
  String? _localeId;
  List<String?> _cands = [null]; // locales to try in order, offline only
  int _ci = 0;
  void Function(String, bool)? _cb;
  String micError = '';

  Future<void> init() async {
    try {
      sttReady = await _stt.initialize(
        onError: (e) {
          // This phone's recogniser has no offline pack for that language: try the next one instead of just stopping.
          if (listening && e.errorMsg.contains('language') && _ci + 1 < _cands.length) {
            _ci++;
            Future.delayed(const Duration(milliseconds: 400), _begin);
            return;
          }
          listening = false;
          if (e.errorMsg.contains('language')) micError = 'Offline voice pack missing - please type';
          notifyListeners();
        },
        onStatus: (s) {
          if (s == 'done' || s == 'notListening') {
            listening = false;
            notifyListeners();
          }
        },
      );
      if (sttReady) {
        final locales = await _stt.locales();
        final hi = locales.where((l) => l.localeId.toLowerCase().startsWith('hi'));
        final en = locales.where((l) => l.localeId.toLowerCase().startsWith('en_in') || l.localeId.toLowerCase().startsWith('en-in'));
        _localeId = hi.isNotEmpty ? hi.first.localeId : (en.isNotEmpty ? en.first.localeId : null);
        final anyEn = locales.where((l) => l.localeId.toLowerCase().startsWith('en'));
        final c = <String?>[
          if (en.isNotEmpty) en.first.localeId,
          if (hi.isNotEmpty) hi.first.localeId,
          if (anyEn.isNotEmpty) anyEn.first.localeId,
        ];
        _cands = c.toSet().toList();
        if (_cands.isEmpty) _cands = [null];
        sttMessage = 'Offline voice input on (${_localeId ?? 'default language'})';
      } else {
        sttMessage = 'Voice input is not available on this phone. Please type.';
      }
    } catch (_) {
      sttReady = false;
      sttMessage = 'Voice input is not available on this phone. Please type.';
    }
    try {
      final langs = await _tts.getLanguages;
      final hasHi = (langs as List?)?.any((l) => '$l'.toLowerCase().startsWith('hi')) ?? false;
      if (hasHi) {
        await _tts.setLanguage('hi-IN');
        // Only use a voice that does not need the network.
        final voices = await _tts.getVoices;
        final offline = (voices as List?)?.cast<Map>().where((v) =>
            '${v['locale']}'.toLowerCase().replaceAll('_', '-').startsWith('hi') &&
            '${v['network_required']}' != '1' &&
            '${v['features']}'.contains('notInstalled') == false);
        if (offline != null && offline.isNotEmpty) {
          await _tts.setVoice({'name': '${offline.first['name']}', 'locale': '${offline.first['locale']}'});
          ttsReady = true;
        }
      }
      _tts.setCompletionHandler(() {
        speaking = false;
        notifyListeners();
      });
    } catch (_) {
      ttsReady = false;
    }
    notifyListeners();
  }

  Future<void> listen(void Function(String text, bool isFinal) onText) async {
    if (!sttReady || listening) return;
    listening = true;
    micError = '';
    _cb = onText;
    notifyListeners();
    await _begin();
  }

  Future<void> _begin() async {
    try {
      await _stt.listen(
        onResult: (r) => _cb?.call(r.recognizedWords, r.finalResult),
        localeId: _cands[_ci],
        listenFor: const Duration(seconds: 20),
        pauseFor: const Duration(seconds: 3),
        listenOptions: SpeechListenOptions(
          onDevice: true, // never fall back to an online recogniser
          partialResults: true,
          cancelOnError: true,
          listenMode: ListenMode.dictation,
        ),
      );
    } catch (_) {
      listening = false;
      sttMessage = 'Voice input could not start offline. Please type.';
      notifyListeners();
    }
  }

  Future<void> stopListening() async {
    try {
      await _stt.stop();
    } catch (_) {}
    listening = false;
    notifyListeners();
  }

  Future<void> speak(String text) async {
    if (!ttsReady) return;
    speaking = true;
    notifyListeners();
    try {
      await _tts.speak(text);
    } catch (_) {
      speaking = false;
      notifyListeners();
    }
  }

  Future<void> stopSpeaking() async {
    try {
      await _tts.stop();
    } catch (_) {}
    speaking = false;
    notifyListeners();
  }
}
