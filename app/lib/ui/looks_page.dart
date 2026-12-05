import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/providers.dart';
import '../data/content.dart';
import '../logic/format.dart';
import 'deal_page.dart';
import 'glass.dart';
import 'theme.dart';
import 'widgets/common.dart';
import 'widgets/sub_page.dart';

enum LookFilter { all, him, her, budget }

const lookFilterLabels = {
  LookFilter.all: 'All combos',
  LookFilter.him: 'Shirt + pant (him)',
  LookFilter.her: 'Top + jeans (her)',
  LookFilter.budget: 'Pair under ₹1,000',
};

bool _matches(ResolvedLook l, LookFilter f) => switch (f) {
      LookFilter.all => true,
      LookFilter.him => l.look.who == 'him',
      LookFilter.her => l.look.who == 'her',
      LookFilter.budget => l.look.who != 'couple' && l.total < 1000,
    };

final lookFilterProvider = StateProvider<LookFilter>((ref) => LookFilter.all);

/// Looks whose every piece has a live price, or null while loading.
final resolvedLooksProvider = Provider<List<ResolvedLook>?>((ref) {
  final looks = ref.watch(looksProvider).valueOrNull;
  final c = ref.watch(catalogProvider).valueOrNull;
  if (looks == null || c == null) return null;
  return resolveLooks(looks, c, ref.watch(nowProvider)());
});

/// The Looks tab: shirt + pant colour combos, each piece a real Amazon product.
class LooksPage extends ConsumerWidget {
  const LooksPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final all = ref.watch(resolvedLooksProvider);
    final failed = ref.watch(looksProvider).hasError && all == null;
    final f = ref.watch(lookFilterProvider);
    final shown = (all ?? const <ResolvedLook>[]).where((l) => _matches(l, f)).toList();
    return RefreshIndicator(
      edgeOffset: MediaQuery.paddingOf(context).top,
      onRefresh: () async {
        ref.invalidate(looksProvider);
        ref.invalidate(catalogProvider);
        await ref.read(catalogProvider.future);
      },
      child: CustomScrollView(
        slivers: [
          const GlassTopGap(extra: 4),
          const SliverToBoxAdapter(
            child: PageIntro(
              'Shirt + pant combos that always work',
              kicker: 'Looks',
              body: 'Colour pairs that look good together, with real pieces on Amazon and the total for both.',
            ),
          ),
          SliverToBoxAdapter(
            child: SizedBox(
              height: 56,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                scrollDirection: Axis.horizontal,
                children: [
                  for (final x in LookFilter.values)
                    Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: GlassChip(
                        label: lookFilterLabels[x]!,
                        selected: f == x,
                        onTap: () {
                          ref.read(lookFilterProvider.notifier).state = x;
                          ref.read(analyticsProvider).filter('looks', x.name);
                        },
                      ),
                    ),
                ],
              ),
            ),
          ),
          if (all == null)
            SliverFillRemaining(
              hasScrollBody: false,
              child: failed
                  ? StateMessage(
                      icon: Icons.wifi_off,
                      title: 'Couldn\'t load looks',
                      action: 'Try again',
                      onAction: () => ref.invalidate(looksProvider),
                    )
                  : const Center(child: CircularProgressIndicator()),
            )
          else if (shown.isEmpty)
            const SliverFillRemaining(
              hasScrollBody: false,
              child: StateMessage(icon: Icons.checkroom, title: 'No look matches that filter today'),
            )
          else
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(16, 14, 16, 0),
              sliver: SliverList.separated(
                itemCount: shown.length,
                separatorBuilder: (_, __) => const SizedBox(height: 16),
                itemBuilder: (_, i) => LookCard(shown[i], from: 'looks'),
              ),
            ),
          if (shown.isNotEmpty) SliverToBoxAdapter(child: _AsOf(shown)),
          const SliverToBoxAdapter(child: Disclosure(withPriceNote: true)),
          const GlassBottomGap(),
        ],
      ),
    );
  }
}

class _AsOf extends StatelessWidget {
  const _AsOf(this.looks);
  final List<ResolvedLook> looks;
  @override
  Widget build(BuildContext context) {
    DateTime? oldest;
    for (final l in looks) {
      final c = l.checkedAt;
      if (c != null && (oldest == null || c.isBefore(oldest))) oldest = c;
    }
    if (oldest == null) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 18, 20, 0),
      child: Text('#ad · Prices as of ${istDateTime(oldest)}. Pieces are sold separately on Amazon.',
          style: Theme.of(context).textTheme.bodySmall?.copyWith(color: context.tones.muted)),
    );
  }
}

/// One look: both pieces with their prices, the total for the pair, why it works and styling tips.
class LookCard extends ConsumerWidget {
  const LookCard(this.l, {super.key, required this.from, this.compact = false});
  final ResolvedLook l;
  final String from;

  /// Home's "Look of the day": no tips; tapping the card opens the full look.
  final bool compact;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Theme.of(context).textTheme;
    final look = l.look;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: compact ? () => LookPage.open(context, ref, l, from: from) : null,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(children: [
                for (final c in look.palette)
                  Container(
                    width: 16,
                    height: 16,
                    margin: const EdgeInsets.only(right: 4),
                    decoration: BoxDecoration(
                      color: c,
                      shape: BoxShape.circle,
                      border: Border.all(color: Colors.black.withValues(alpha: 0.15)),
                    ),
                  ),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(look.occasion.toUpperCase(),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: t.labelSmall?.copyWith(color: Brand.coral, fontWeight: FontWeight.w800, letterSpacing: 0.8)),
                ),
              ]),
              const SizedBox(height: 6),
              Text(look.name, style: t.titleLarge?.copyWith(fontWeight: FontWeight.w800, letterSpacing: -0.3)),
              const SizedBox(height: 12),
              IntrinsicHeight(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (var i = 0; i < l.pieces.length; i++) ...[
                      if (i > 0)
                        Center(
                          child: Container(
                            width: 26,
                            height: 26,
                            margin: const EdgeInsets.symmetric(horizontal: 4),
                            decoration: const BoxDecoration(color: Brand.coral, shape: BoxShape.circle),
                            child: const Icon(Icons.add, size: 18, color: Colors.white),
                          ),
                        ),
                      Expanded(child: _Piece(l.pieces[i], from: from)),
                    ],
                  ],
                ),
              ),
              const SizedBox(height: 12),
              Wrap(
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 8,
                runSpacing: 4,
                children: [
                  Text('Both for', style: TextStyle(color: context.tones.muted)),
                  Text(money(l.total), style: t.titleLarge?.copyWith(fontWeight: FontWeight.w900, color: Brand.deep)),
                  if (l.mrp > l.total)
                    Text(money(l.mrp),
                        style: t.bodySmall?.copyWith(color: context.tones.muted, decoration: TextDecoration.lineThrough)),
                  if (l.save > 0)
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(color: context.tones.goodSoft, borderRadius: BorderRadius.circular(999)),
                      child: Text('You save ${money(l.save)}',
                          style: TextStyle(color: context.tones.good, fontWeight: FontWeight.w700, fontSize: 12.5)),
                    ),
                ],
              ),
              const SizedBox(height: 10),
              Text(look.why, style: const TextStyle(height: 1.4)),
              if (!compact && look.tips.isNotEmpty) ...[
                const SizedBox(height: 12),
                Text('Style tips', style: t.labelLarge?.copyWith(fontWeight: FontWeight.w800)),
                const SizedBox(height: 6),
                for (final tip in look.tips)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      const Padding(
                        padding: EdgeInsets.only(top: 2),
                        child: Icon(Icons.check_circle, size: 16, color: Brand.coral),
                      ),
                      const SizedBox(width: 8),
                      Expanded(child: Text(tip)),
                    ]),
                  ),
              ],
              if (compact) ...[
                const SizedBox(height: 10),
                const Text('See the look →', style: TextStyle(color: Brand.deep, fontWeight: FontWeight.w800)),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _Piece extends ConsumerWidget {
  const _Piece(this.p, {required this.from});
  final LookPiece p;
  final String from;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Theme.of(context).textTheme;
    return Material(
      type: MaterialType.transparency,
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => DealPage.open(context, p.deal, from: 'look_$from'),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            AspectRatio(aspectRatio: 0.8, child: ProductImage(p.deal.imageUrl, radius: 16, padding: 6)),
            const SizedBox(height: 6),
            Row(children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                decoration: BoxDecoration(
                  color: Brand.coral.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(999),
                ),
                child: Text(p.role.toUpperCase(),
                    style: const TextStyle(color: Brand.deep, fontSize: 10.5, fontWeight: FontWeight.w800)),
              ),
              const Spacer(),
              Text(money(p.deal.price), style: t.titleSmall?.copyWith(fontWeight: FontWeight.w800)),
            ]),
            const SizedBox(height: 4),
            Text(p.deal.shortTitle,
                maxLines: 2, overflow: TextOverflow.ellipsis, style: t.bodySmall?.copyWith(height: 1.25)),
          ],
        ),
      ),
    );
  }
}

/// One look on its own screen (from Home's look of the day), with more looks under it.
class LookPage extends ConsumerWidget {
  const LookPage(this.l, {super.key});
  final ResolvedLook l;

  static Future<void> open(BuildContext context, WidgetRef ref, ResolvedLook l, {required String from}) {
    ref.read(analyticsProvider).screen('look');
    ref.read(analyticsProvider).select('look', l.look.slug, from: from);
    return Navigator.of(context).push(MaterialPageRoute(builder: (_) => LookPage(l)));
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final more = (ref.watch(resolvedLooksProvider) ?? const <ResolvedLook>[])
        .where((x) => x.look.slug != l.look.slug && x.look.who == l.look.who)
        .take(3)
        .toList();
    return SubPage(
      title: 'Look',
      screen: 'look',
      webUrl: l.look.pageUrl,
      slivers: [
        SliverPadding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
          sliver: SliverToBoxAdapter(child: LookCard(l, from: 'look')),
        ),
        if (l.checkedAt != null)
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 0),
              child: Text('#ad · Prices as of ${istDateTime(l.checkedAt!)}. Pieces are sold separately on Amazon.',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(color: context.tones.muted)),
            ),
          ),
        if (more.isNotEmpty) ...[
          const SliverToBoxAdapter(child: SectionTitle('More looks like this')),
          SliverPadding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            sliver: SliverList.separated(
              itemCount: more.length,
              separatorBuilder: (_, __) => const SizedBox(height: 16),
              itemBuilder: (_, i) => LookCard(more[i], from: 'look_more', compact: true),
            ),
          ),
        ],
        SliverToBoxAdapter(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 18, 16, 0),
            child: OutlinedButton(
              onPressed: () {
                ref.read(tabProvider.notifier).state = Tabs.looks;
                Navigator.of(context).popUntil((r) => r.isFirst);
              },
              child: const Text('See all looks'),
            ),
          ),
        ),
        const SliverToBoxAdapter(child: Disclosure(withPriceNote: true)),
      ],
    );
  }
}

