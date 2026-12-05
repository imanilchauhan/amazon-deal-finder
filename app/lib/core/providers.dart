import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../data/catalog.dart';
import '../data/collections.dart';
import '../data/content.dart';
import 'config.dart';
import '../data/saved.dart';
import '../data/taxonomy.dart';
import '../logic/rules.dart';
import 'screenshots.dart';
import '../services/analytics.dart';
import '../services/links.dart';

/// The clock, overridable in tests.
final nowProvider = Provider<DateTime Function()>((ref) => () => DateTime.now().toUtc());

Future<Directory> _cacheDir() => getApplicationSupportDirectory();

final catalogRepositoryProvider = Provider<CatalogRepository>((ref) => CatalogRepository(dir: _cacheDir));
final collectionsRepositoryProvider =
    Provider<CollectionsRepository>((ref) => CollectionsRepository(dir: _cacheDir));

/// Saved copy first (instant open, works offline), then the fresh download replaces it.
final catalogProvider = StreamProvider<Catalog>((ref) => ref.watch(catalogRepositoryProvider).watch());
final collectionsProvider =
    StreamProvider<Collections>((ref) => ref.watch(collectionsRepositoryProvider).watch());
final taxonomyProvider = FutureProvider<Taxonomy>((ref) => Taxonomy.load());

/// Outfit combos, buying guides and sale seasons (built with the website; saved copy offline).
final looksProvider = StreamProvider<List<Look>>(
    (ref) => ContentRepository(AppConfig.looksUrl, 'looks.json', Look.parse, dir: _cacheDir).watch());
final guidesProvider = StreamProvider<List<Guide>>(
    (ref) => ContentRepository(AppConfig.guidesUrl, 'guides.json', Guide.parse, dir: _cacheDir).watch());
final seasonsProvider = StreamProvider<List<Season>>(
    (ref) => ContentRepository(AppConfig.seasonsUrl, 'season.json', Season.parse, dir: _cacheDir).watch());

/// Set in main() once SharedPreferences is ready (null in tests = in-memory only).
final prefsProvider = Provider<SharedPreferences?>((ref) => null);
final savedProvider =
    StateNotifierProvider<SavedNotifier, List<String>>((ref) => SavedNotifier(ref.watch(prefsProvider)));

final linksProvider = Provider<Links>((ref) => const Links());
final analyticsProvider = Provider<Analytics>((ref) => const Analytics());

/// Bottom tabs, in order.
class Tabs {
  Tabs._();
  static const home = 0, deals = 1, looks = 2, collections = 3, saved = 4;
}

/// Bottom navigation tab, and the query the Deals tab should show (set from the home Ask bar).
final tabProvider = StateProvider<int>((ref) => Screenshots.startTab);
final dealsQueryProvider = StateProvider<String>((ref) => '');
final dealsDepartmentProvider = StateProvider<String?>((ref) => null);
final homeMoodProvider = StateProvider<Mood>((ref) => Mood.all);
