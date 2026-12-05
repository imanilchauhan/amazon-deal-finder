import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/providers.dart';
import '../data/content.dart';
import '../logic/rules.dart';
import '../models/deal.dart';
import 'guides_page.dart';
import 'widgets/common.dart';
import 'widgets/deal_card.dart';
import 'widgets/sub_page.dart';

/// The sale running today (India time), if any.
final currentSeasonProvider = Provider<Season?>((ref) {
  final seasons = ref.watch(seasonsProvider).valueOrNull;
  if (seasons == null) return null;
  return currentSeason(seasons, ref.watch(nowProvider)());
});

List<Deal> seasonDeals(Season s, List<Deal> live, DateTime now) =>
    withoutVariants(live.where((d) => d.priceFresh(now) && d.discountPct >= s.minDiscount));

/// Home banner for the sale that is running.
class SeasonBanner extends ConsumerWidget {
  const SeasonBanner(this.s, {super.key, required this.count});
  final Season s;
  final int count;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Theme.of(context).textTheme;
    return Card(
      clipBehavior: Clip.antiAlias,
      color: s.color,
      child: InkWell(
        splashColor: Colors.white24,
        onTap: () => SeasonPage.open(context, ref, s, from: 'home_banner'),
        child: Container(
          decoration: BoxDecoration(
            gradient: LinearGradient(
              colors: [s.color, Color.lerp(s.color, const Color(0xFFE5484D), 0.35)!],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
          ),
          padding: const EdgeInsets.fromLTRB(16, 14, 12, 14),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(s.name.toUpperCase(),
                        style: t.labelSmall?.copyWith(
                            color: Colors.white70, fontWeight: FontWeight.w800, letterSpacing: 1.2)),
                    const SizedBox(height: 4),
                    Text(s.title,
                        style: t.titleLarge?.copyWith(color: Colors.white, fontWeight: FontWeight.w900, height: 1.1)),
                    const SizedBox(height: 4),
                    Text('$count deals at ${s.minDiscount}% off or more',
                        style: t.bodySmall?.copyWith(color: Colors.white.withValues(alpha: 0.85))),
                  ],
                ),
              ),
              const Icon(Icons.arrow_forward_rounded, color: Colors.white),
            ],
          ),
        ),
      ),
    );
  }
}

/// The sale screen: every live deal at the season's minimum discount, plus its guide.
class SeasonPage extends ConsumerWidget {
  const SeasonPage(this.s, {super.key});
  final Season s;

  static Future<void> open(BuildContext context, WidgetRef ref, Season s, {required String from}) {
    ref.read(analyticsProvider).screen('season');
    ref.read(analyticsProvider).select('season', s.slug, from: from);
    return Navigator.of(context).push(MaterialPageRoute(builder: (_) => SeasonPage(s)));
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final c = ref.watch(catalogProvider).valueOrNull;
    final now = ref.watch(nowProvider)();
    final deals = c == null ? const <Deal>[] : seasonDeals(s, c.live, now);
    Guide? guide;
    for (final g in ref.watch(guidesProvider).valueOrNull ?? const <Guide>[]) {
      if (g.slug == s.guide) guide = g;
    }
    return SubPage(
      title: s.name,
      screen: 'season',
      webUrl: s.pageUrl,
      slivers: [
        SliverToBoxAdapter(child: PageIntro(s.title, kicker: s.name, body: s.subtitle)),
        if (guide != null)
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(16, 14, 16, 0),
            sliver: SliverToBoxAdapter(child: GuideTile(guide, from: 'season')),
          ),
        SliverToBoxAdapter(child: SectionTitle('${deals.length} deals at ${s.minDiscount}% off or more')),
        if (c == null)
          const SliverFillRemaining(hasScrollBody: false, child: Center(child: CircularProgressIndicator()))
        else if (deals.isEmpty)
          const SliverFillRemaining(
            hasScrollBody: false,
            child: StateMessage(icon: Icons.local_offer_outlined, title: 'No sale deals right now'),
          )
        else
          DealGrid(deals),
        const SliverToBoxAdapter(child: Disclosure(withPriceNote: true)),
      ],
    );
  }
}
