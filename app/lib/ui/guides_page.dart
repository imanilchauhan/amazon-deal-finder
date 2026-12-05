import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/config.dart';
import '../core/providers.dart';
import '../data/catalog.dart';
import '../data/content.dart';
import '../models/deal.dart';
import 'theme.dart';
import 'widgets/common.dart';
import 'widgets/deal_card.dart';
import 'widgets/sub_page.dart';

const _months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
    'November', 'December'];

/// "2026-11-14" -> "14 November 2026".
String longDay(String day) {
  final p = day.split('-').map(int.tryParse).toList();
  if (p.length != 3 || p.contains(null)) return day;
  return '${p[2]} ${_months[p[1]! - 1]} ${p[0]}';
}

List<Deal> guideDeals(Guide g, Catalog c, DateTime now) =>
    [for (final a in g.asins) if (c.byAsin(a) case final d? when d.priceFresh(now)) d];

/// All buying guides.
class GuidesPage extends ConsumerWidget {
  const GuidesPage({super.key});

  static Future<void> open(BuildContext context, WidgetRef ref, {required String from}) {
    ref.read(analyticsProvider).screen('guides');
    ref.read(analyticsProvider).select('guide', 'all', from: from);
    return Navigator.of(context).push(MaterialPageRoute(builder: (_) => const GuidesPage()));
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final guides = ref.watch(guidesProvider);
    return SubPage(
      title: 'Buying guides',
      screen: 'guides',
      webUrl: '${AppConfig.siteUrl}/guides',
      slivers: [
        const SliverToBoxAdapter(
          child: PageIntro('Buying guides',
              body: 'Plain advice on what to look for, with the live Amazon deals that match each guide.'),
        ),
        const SliverToBoxAdapter(child: SizedBox(height: 16)),
        ...guides.when(
          loading: () => [
            const SliverFillRemaining(hasScrollBody: false, child: Center(child: CircularProgressIndicator())),
          ],
          error: (e, _) => [
            SliverFillRemaining(
              hasScrollBody: false,
              child: StateMessage(
                icon: Icons.wifi_off,
                title: 'Couldn\'t load guides',
                action: 'Try again',
                onAction: () => ref.invalidate(guidesProvider),
              ),
            ),
          ],
          data: (gs) => [
            SliverPadding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              sliver: SliverList.separated(
                itemCount: gs.length,
                separatorBuilder: (_, __) => const SizedBox(height: 10),
                itemBuilder: (_, i) => GuideTile(gs[i], from: 'guides'),
              ),
            ),
          ],
        ),
      ],
    );
  }
}

/// A guide card: three product photos, title and the number of live deals.
class GuideTile extends ConsumerWidget {
  const GuideTile(this.g, {super.key, required this.from, this.width});
  final Guide g;
  final String from;
  final double? width;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final c = ref.watch(catalogProvider).valueOrNull;
    final now = ref.watch(nowProvider)();
    final deals = c == null ? const <Deal>[] : guideDeals(g, c, now);
    final t = Theme.of(context).textTheme;
    final card = Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => GuidePage.open(context, ref, g, from: from),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              SizedBox(
                width: 64,
                height: 64,
                child: deals.isEmpty
                    ? DecoratedBox(
                        decoration: BoxDecoration(
                            color: Brand.coral.withValues(alpha: 0.10), borderRadius: BorderRadius.circular(14)),
                        child: const Icon(Icons.menu_book_rounded, color: Brand.coral),
                      )
                    : ProductImage(deals.first.imageUrl, radius: 14, padding: 4),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(g.title,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: t.titleSmall?.copyWith(fontWeight: FontWeight.w800, height: 1.2)),
                    const SizedBox(height: 4),
                    Text(deals.isEmpty ? 'Buying advice' : '${deals.length} live deals · Buying advice',
                        style: t.bodySmall?.copyWith(color: context.tones.muted)),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right_rounded),
            ],
          ),
        ),
      ),
    );
    return width == null ? card : SizedBox(width: width, child: card);
  }
}

/// One guide: the advice, then the live deals that match, then the FAQ.
class GuidePage extends ConsumerStatefulWidget {
  const GuidePage(this.g, {super.key});
  final Guide g;

  static Future<void> open(BuildContext context, WidgetRef ref, Guide g, {required String from}) {
    ref.read(analyticsProvider).screen('guide');
    ref.read(analyticsProvider).select('guide', g.slug, from: from);
    return Navigator.of(context).push(MaterialPageRoute(builder: (_) => GuidePage(g)));
  }

  @override
  ConsumerState<GuidePage> createState() => _GuidePageState();
}

class _GuidePageState extends ConsumerState<GuidePage> {
  final _dealsKey = GlobalKey();

  @override
  Widget build(BuildContext context) {
    final g = widget.g;
    final c = ref.watch(catalogProvider).valueOrNull;
    final now = ref.watch(nowProvider)();
    final deals = c == null ? const <Deal>[] : guideDeals(g, c, now);
    final t = Theme.of(context).textTheme;
    final body = TextStyle(height: 1.5, fontSize: 15.5, color: t.bodyLarge?.color);
    return SubPage(
      title: 'Guide',
      screen: 'guide',
      webUrl: g.pageUrl,
      slivers: [
        SliverToBoxAdapter(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(20, 8, 20, 0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(g.title, style: t.headlineSmall?.copyWith(fontWeight: FontWeight.w800, letterSpacing: -0.4)),
                const SizedBox(height: 6),
                Text('By the CartCrush team · Reviewed ${longDay(g.reviewed)}',
                    style: t.bodySmall?.copyWith(color: context.tones.muted)),
                if (deals.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  FilledButton.tonalIcon(
                    onPressed: () => Scrollable.ensureVisible(_dealsKey.currentContext!,
                        duration: const Duration(milliseconds: 400), curve: Curves.easeOut),
                    icon: const Icon(Icons.arrow_downward_rounded, size: 18),
                    label: Text('Jump to ${deals.length} live deals'),
                  ),
                ],
                const SizedBox(height: 14),
                for (final p in g.intro) Padding(padding: const EdgeInsets.only(bottom: 10), child: Text(p, style: body)),
                for (final s in g.sections) ...[
                  const SizedBox(height: 8),
                  Text(s.heading, style: t.titleMedium?.copyWith(fontWeight: FontWeight.w800)),
                  const SizedBox(height: 8),
                  for (final p in s.paras) Padding(padding: const EdgeInsets.only(bottom: 10), child: Text(p, style: body)),
                  for (final p in s.points)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        const Padding(
                          padding: EdgeInsets.only(top: 7, right: 10),
                          child: CircleAvatar(radius: 3, backgroundColor: Brand.coral),
                        ),
                        Expanded(child: Text(p, style: body)),
                      ]),
                    ),
                ],
              ],
            ),
          ),
        ),
        SliverToBoxAdapter(child: SectionTitle(g.dealsHeading, key: _dealsKey)),
        if (deals.isEmpty)
          const SliverToBoxAdapter(
            child: Padding(
              padding: EdgeInsets.symmetric(horizontal: 20),
              child: Text('No live deals match this guide right now. We check Amazon every few hours.'),
            ),
          )
        else
          DealGrid(deals),
        if (g.faq.isNotEmpty) ...[
          const SliverToBoxAdapter(child: SectionTitle('Questions people ask')),
          SliverPadding(
            padding: const EdgeInsets.symmetric(horizontal: 12),
            sliver: SliverList.list(children: [
              for (final (q, a) in g.faq)
                ExpansionTile(
                  shape: const Border(),
                  collapsedShape: const Border(),
                  title: Text(q, style: const TextStyle(fontWeight: FontWeight.w700)),
                  childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
                  children: [Align(alignment: Alignment.centerLeft, child: Text(a, style: body))],
                ),
            ]),
          ),
        ],
        const SliverToBoxAdapter(child: Disclosure(withPriceNote: true)),
      ],
    );
  }
}

