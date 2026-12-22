// Where SharedStore keeps its data. A real backend later = another class that implements this interface.
import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';

abstract class SharedStoreRepository {
  Future<Map<String, dynamic>?> load();
  Future<void> save(Map<String, dynamic> data);
}

/// On-phone storage: the same shared_preferences the rest of the app already uses.
class LocalSharedStore implements SharedStoreRepository {
  static const _key = 'shared_store_v1';
  final SharedPreferences _prefs;
  LocalSharedStore(this._prefs);

  @override
  Future<Map<String, dynamic>?> load() async {
    final s = _prefs.getString(_key);
    if (s == null || s.isEmpty) return null;
    try {
      return jsonDecode(s) as Map<String, dynamic>;
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> save(Map<String, dynamic> data) async {
    await _prefs.setString(_key, jsonEncode(data));
  }
}
