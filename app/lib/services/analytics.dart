import 'package:firebase_analytics/firebase_analytics.dart';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/deal.dart';
import 'push.dart';

/// Anonymous usage stats (Firebase Analytics / GA4): which screens people open, what they search,
/// which deals they view and which they open on Amazon. No account, no name, no email, no
/// advertising ID. People can turn it off in About.
class Analytics {
  const Analytics();

  static const prefKey = 'analytics_on';

  static bool enabled(SharedPreferences? prefs) => Push.available && (prefs?.getBool(prefKey) ?? true);

  FirebaseAnalytics? get _fa => Push.available ? FirebaseAnalytics.instance : null;

  /// Call once at start-up: applies the person's choice from About.
  static Future<void> init(SharedPreferences? prefs) async {
    if (!Push.available) return;
    try {
      await FirebaseAnalytics.instance.setAnalyticsCollectionEnabled(prefs?.getBool(prefKey) ?? true);
    } catch (e) {
      debugPrint('analytics unavailable: $e');
    }
  }

  static Future<void> setEnabled(SharedPreferences prefs, bool on) async {
    await prefs.setBool(prefKey, on);
    if (!Push.available) return;
    try {
      await FirebaseAnalytics.instance.setAnalyticsCollectionEnabled(on);
    } catch (e) {
      debugPrint('analytics: $e');
    }
  }

  Future<void> _log(String name, [Map<String, Object>? params]) async {
    final fa = _fa;
    if (fa == null) return;
    try {
      await fa.logEvent(name: name, parameters: params);
    } catch (e) {
      debugPrint('analytics: $e');
    }
  }

  static String _cut(String s, [int n = 100]) => s.length <= n ? s : s.substring(0, n);

  static Map<String, Object> _deal(Deal d) => {
        'item_id': d.asin,
        'item_name': _cut(d.shortTitle),
        'item_category': d.department,
        'item_category2': d.category,
        'discount_pct': d.discountPct,
        'trending': d.trending(DateTime.now().toUtc()) ? 1 : 0,
      };

  Future<void> screen(String name) async {
    final fa = _fa;
    if (fa == null) return;
    try {
      await fa.logScreenView(screenName: name, screenClass: name);
    } catch (e) {
      debugPrint('analytics: $e');
    }
  }

  Future<void> search(String query, {required String from}) =>
      _log('search', {'search_term': _cut(query.trim()), 'from': from});

  Future<void> viewDeal(Deal d, {required String from}) => _log('view_item', {..._deal(d), 'from': from});

  /// The money event: someone tapped through to Amazon.
  Future<void> amazonClick(Deal d, {required String from}) => _log('amazon_click', {..._deal(d), 'from': from});

  Future<void> save(Deal? d, String asin, {required bool saved}) =>
      _log(saved ? 'add_to_wishlist' : 'remove_from_wishlist', d == null ? {'item_id': asin} : _deal(d));

  Future<void> share(Deal d) => _log('share', {..._deal(d), 'method': 'system', 'content_type': 'deal'});

  Future<void> openWebsite(String url, {required String from}) =>
      _log('open_website', {'link_url': _cut(url), 'from': from});

  Future<void> openSocial(String network) => _log('open_social', {'network': network});

  /// Someone opened a look, guide, category or sale (content_type: look, guide, department, season).
  Future<void> select(String type, String id, {required String from}) =>
      _log('select_content', {'content_type': type, 'item_id': _cut(id), 'from': from});

  /// A filter chip on a list (Looks: him/her/budget, a category inside a department).
  Future<void> filter(String screen, String value) => _log('filter', {'screen': screen, 'value': _cut(value)});
}
