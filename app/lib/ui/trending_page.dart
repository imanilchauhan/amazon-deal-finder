import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/config.dart';
import '../core/providers.dart';
import '../data/catalog.dart';
import '../logic/rules.dart';
import '../models/deal.dart';
import 'widgets/common.dart';
import 'widgets/deal_card.dart';
import 'widgets/sub_page.dart';

/// What India is buying today: products on Amazon's Best Sellers lists, best rank first.
List<Deal> trendingDeals(Catalog c, DateTime now) {
  final list = c.live.where((d) => d.priceFresh(now) && d.trending(now)).toList()
    ..sort((a, b) {
      final r = (a.trendRank == 0 ? 99 : a.trendRank) - (b.trendRank == 0 ? 99 : b.trendRank);
      if (r != 0) return r;
      return b.discountPct - a.discountPct;
    });
  return withoutVariants(list);
}

class TrendingPage extends ConsumerWidget {
  const TrendingPage({super.key});

  static Future<void> open(BuildContext context, WidgetRef ref, {required String from}) {
    ref.read(analyticsProvider).screen('trending');
    ref.read(analyticsProvider).select('trending', 'all', from: from);
    return Navigator.of(context).push(MaterialPageRoute(builder: (_) => const TrendingPage()));
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final c = ref.watch(catalogProvider).valueOrNull;
    final now = ref.watch(nowProvider)();
    final deals = c == null ? const <Deal>[] : trendingDeals(c, now);
    return SubPage(
      title: 'Trending',
      screen: 'trending',
      webUrl: '${AppConfig.siteUrl}/trending',
      slivers: [
        SliverToBoxAdapter(
          child: PageIntro(
            'What India is buying today',
            kicker: '📈 Trending on Amazon',
            body: '${deals.length} products from Amazon\'s Best Sellers lists right now. '
                'Some are discounted, some are just popular.',
          ),
        ),
        const SliverToBoxAdapter(child: SizedBox(height: 16)),
        if (c == null)
          const SliverFillRemaining(hasScrollBody: false, child: Center(child: CircularProgressIndicator()))
        else if (deals.isEmpty)
          const SliverFillRemaining(
            hasScrollBody: false,
            child: StateMessage(
                icon: Icons.trending_up, title: 'We\'re checking Amazon\'s lists', body: 'Back in a few hours.'),
          )
        else
          DealGrid(deals),
        const SliverToBoxAdapter(child: Disclosure(withPriceNote: true)),
      ],
    );
  }
}
