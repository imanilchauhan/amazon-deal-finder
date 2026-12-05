import 'dart:convert';
import 'dart:io';
import 'dart:ui' show Color;

import 'package:http/http.dart' as http;

import '../core/config.dart';
import '../models/deal.dart';
import 'catalog.dart';

List<String> _strs(Object? v) => v is List ? v.whereType<String>().toList() : const [];
String _s(Object? v) => v is String ? v : '';

Color _hex(String s) {
  final h = s.replaceAll('#', '');
  final v = int.tryParse(h.length == 6 ? 'FF$h' : h, radix: 16);
  return Color(v ?? 0xFF999999);
}

/// India-time calendar day ("2026-12-06") for a UTC instant.
String istDay(DateTime nowUtc) => nowUtc.add(const Duration(hours: 5, minutes: 30)).toIso8601String().substring(0, 10);

// ---------------------------------------------------------------- Looks

class LookItem {
  const LookItem(this.asin, this.role);
  final String asin;
  final String role;
}

/// A shirt + pant colour combo (same data as cartcrush.in/looks).
class Look {
  const Look({
    required this.slug,
    required this.who,
    required this.name,
    required this.occasion,
    required this.palette,
    required this.why,
    required this.tips,
    required this.items,
  });
  final String slug;
  final String who; // him, her, couple
  final String name;
  final String occasion;
  final List<Color> palette;
  final String why;
  final List<String> tips;
  final List<LookItem> items;

  String get pageUrl => '${AppConfig.siteUrl}/looks#$slug';

  static Look? fromJson(Map<String, dynamic> j) {
    final items = [
      for (final i in (j['items'] as List? ?? const []))
        if (i is Map && i['asin'] is String) LookItem(i['asin'] as String, _s(i['role'])),
    ];
    if (_s(j['slug']).isEmpty || items.isEmpty) return null;
    return Look(
      slug: _s(j['slug']),
      who: _s(j['who']),
      name: _s(j['name']),
      occasion: _s(j['occasion']),
      palette: _strs(j['palette']).map(_hex).toList(),
      why: _s(j['why']),
      tips: _strs(j['tips']),
      items: items,
    );
  }

  static List<Look> parse(String body) {
    final j = jsonDecode(body) as Map<String, dynamic>;
    return [
      for (final l in (j['looks'] as List? ?? const []))
        if (l is Map) Look.fromJson(l.cast<String, dynamic>()),
    ].whereType<Look>().toList();
  }
}

class LookPiece {
  const LookPiece(this.role, this.deal);
  final String role;
  final Deal deal;
}

/// A look whose every piece has a price checked in the last 24 hours.
class ResolvedLook {
  const ResolvedLook(this.look, this.pieces);
  final Look look;
  final List<LookPiece> pieces;

  double get total => pieces.fold(0, (s, p) => s + p.deal.price);
  double get mrp => pieces.fold(0, (s, p) => s + (p.deal.originalPrice > p.deal.price ? p.deal.originalPrice : p.deal.price));
  double get save => mrp - total;

  /// The oldest price check among the pieces: the whole look is "as of" this time.
  DateTime? get checkedAt {
    DateTime? oldest;
    for (final p in pieces) {
      final c = p.deal.checkedAt;
      if (c != null && (oldest == null || c.isBefore(oldest))) oldest = c;
    }
    return oldest;
  }
}

List<ResolvedLook> resolveLooks(List<Look> looks, Catalog c, DateTime now) => [
      for (final l in looks)
        if (l.items.every((i) => c.byAsin(i.asin)?.priceFresh(now) == true && c.byAsin(i.asin)!.imageUrl.isNotEmpty))
          ResolvedLook(l, [for (final i in l.items) LookPiece(i.role, c.byAsin(i.asin)!)]),
    ];

/// Same look every time on a given day (India time), a different one tomorrow.
ResolvedLook? lookOfTheDay(List<ResolvedLook> looks, DateTime now) {
  if (looks.isEmpty) return null;
  final day = DateTime.parse(istDay(now)).difference(DateTime(2026)).inDays;
  return looks[day % looks.length];
}

// ---------------------------------------------------------------- Guides

class GuideSection {
  const GuideSection(this.heading, this.paras, this.points);
  final String heading;
  final List<String> paras;
  final List<String> points;
}

/// A buying guide: advice plus the live deals that match it (worked out by the website build).
class Guide {
  const Guide({
    required this.slug,
    required this.title,
    required this.description,
    required this.reviewed,
    required this.intro,
    required this.sections,
    required this.faq,
    required this.dealsHeading,
    required this.asins,
  });
  final String slug;
  final String title;
  final String description;
  final String reviewed;
  final List<String> intro;
  final List<GuideSection> sections;
  final List<(String, String)> faq;
  final String dealsHeading;
  final List<String> asins;

  String get pageUrl => '${AppConfig.siteUrl}/guides/$slug';

  static List<Guide> parse(String body) {
    final j = jsonDecode(body) as Map<String, dynamic>;
    return [
      for (final g in (j['guides'] as List? ?? const []))
        if (g is Map && _s(g['slug']).isNotEmpty)
          Guide(
            slug: _s(g['slug']),
            title: _s(g['title']),
            description: _s(g['description']),
            reviewed: _s(g['reviewed']),
            intro: _strs(g['intro']),
            sections: [
              for (final s in (g['sections'] as List? ?? const []))
                if (s is Map) GuideSection(_s(s['heading']), _strs(s['paras']), _strs(s['points'])),
            ],
            faq: [
              for (final f in (g['faq'] as List? ?? const []))
                if (f is Map) (_s(f['q']), _s(f['a'])),
            ],
            dealsHeading: _s(g['dealsHeading']).isEmpty ? 'Live deals' : _s(g['dealsHeading']),
            asins: _strs(g['asins']),
          ),
    ];
  }
}

// ---------------------------------------------------------------- Seasons

/// A sale season (Black Friday, Christmas…), shown while it runs.
class Season {
  const Season({
    required this.slug,
    required this.name,
    required this.title,
    required this.subtitle,
    required this.start,
    required this.end,
    required this.minDiscount,
    required this.path,
    required this.color,
    this.guide,
  });
  final String slug;
  final String name;
  final String title;
  final String subtitle;
  final String start; // YYYY-MM-DD, India time, inclusive
  final String end;
  final int minDiscount;
  final String path;
  final Color color;
  final String? guide;

  String get pageUrl => '${AppConfig.siteUrl}$path';

  bool runs(DateTime now) {
    final d = istDay(now);
    return d.compareTo(start) >= 0 && d.compareTo(end) <= 0;
  }

  static List<Season> parse(String body) {
    final j = jsonDecode(body) as Map<String, dynamic>;
    return [
      for (final s in (j['seasons'] as List? ?? const []))
        if (s is Map && _s(s['slug']).isNotEmpty && _s(s['start']).length == 10 && _s(s['end']).length == 10)
          Season(
            slug: _s(s['slug']),
            name: _s(s['name']),
            title: _s(s['title']),
            subtitle: _s(s['subtitle']),
            start: _s(s['start']),
            end: _s(s['end']),
            minDiscount: (s['minDiscount'] as num?)?.toInt() ?? 40,
            path: _s(s['path']),
            color: _hex(_s(s['color']).isEmpty ? '#16181d' : _s(s['color'])),
            guide: _s(s['guide']).isEmpty ? null : _s(s['guide']),
          ),
    ];
  }
}

Season? currentSeason(List<Season> seasons, DateTime now) {
  for (final s in seasons) {
    if (s.runs(now)) return s;
  }
  return null;
}

// ---------------------------------------------------------------- Repositories

class ContentRepository<T> {
  ContentRepository(String url, String file, this._parse, {http.Client? client, Future<Directory> Function()? dir})
      : _source = CachedJson(url, file, client: client, dir: dir);
  final CachedJson _source;
  final T Function(String) _parse;

  Stream<T> watch() => _source.watch().map((r) => _parse(r.$1));
}
