import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/config.dart';
import '../core/providers.dart';
import '../data/taxonomy.dart';
import '../logic/rules.dart';
import '../models/deal.dart';
import 'glass.dart';
import 'theme.dart';
import 'widgets/common.dart';
import 'widgets/deal_card.dart';
import 'widgets/sub_page.dart';

/// Live deals in one department, with a chip per category (like the website's department pages).
class DepartmentPage extends ConsumerStatefulWidget {
  const DepartmentPage(this.dept, {super.key});
  final Department dept;

  static Future<void> open(BuildContext context, WidgetRef ref, Department d, {required String from}) {
    ref.read(analyticsProvider).screen('department');
    ref.read(analyticsProvider).select('department', d.slug, from: from);
    return Navigator.of(context).push(MaterialPageRoute(builder: (_) => DepartmentPage(d)));
  }

  @override
  ConsumerState<DepartmentPage> createState() => _DepartmentPageState();
}

class _DepartmentPageState extends ConsumerState<DepartmentPage> {
  String? cat;

  @override
  Widget build(BuildContext context) {
    final d = widget.dept;
    final c = ref.watch(catalogProvider).valueOrNull;
    final now = ref.watch(nowProvider)();
    final inDept = c == null
        ? const <Deal>[]
        : withoutVariants(c.live.where((x) => x.priceFresh(now) && x.department == d.slug));
    final counts = <String, int>{};
    for (final x in inDept) {
      counts[x.category] = (counts[x.category] ?? 0) + 1;
    }
    final cats = d.categories.keys.where((k) => (counts[k] ?? 0) > 0).toList()
      ..sort((a, b) => counts[b]! - counts[a]!);
    final shown = cat == null ? inDept : inDept.where((x) => x.category == cat).toList();
    return SubPage(
      title: d.name,
      screen: 'department',
      webUrl: '${AppConfig.siteUrl}/c/${d.slug}${cat == null ? '' : '/$cat'}',
      slivers: [
        SliverToBoxAdapter(
          child: PageIntro('${d.icon} ${d.name} deals',
              body: '${inDept.length} live deals, biggest discount first. Prices are re-checked every few hours.'),
        ),
        if (cats.length > 1)
          SliverToBoxAdapter(
            child: SizedBox(
              height: 56,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                scrollDirection: Axis.horizontal,
                children: [
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: GlassChip(label: 'All', selected: cat == null, onTap: () => setState(() => cat = null)),
                  ),
                  for (final k in cats)
                    Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: GlassChip(
                        label: '${d.categories[k]} · ${counts[k]}',
                        selected: cat == k,
                        onTap: () {
                          setState(() => cat = k);
                          ref.read(analyticsProvider).filter('department', '${d.slug}/$k');
                        },
                      ),
                    ),
                ],
              ),
            ),
          ),
        const SliverToBoxAdapter(child: SizedBox(height: 16)),
        if (c == null)
          const SliverFillRemaining(hasScrollBody: false, child: Center(child: CircularProgressIndicator()))
        else if (shown.isEmpty)
          const SliverFillRemaining(
            hasScrollBody: false,
            child: StateMessage(icon: Icons.inventory_2_outlined, title: 'No live deals here right now'),
          )
        else
          DealGrid(shown),
        const SliverToBoxAdapter(child: Disclosure(withPriceNote: true)),
      ],
    );
  }
}

/// "Shop by category": a grid of department cards with a photo from each and the deal count.
class DepartmentGrid extends ConsumerWidget {
  const DepartmentGrid({super.key, required this.tax, required this.deals});
  final Taxonomy tax;
  final List<Deal> deals;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final byDept = <String, List<Deal>>{};
    for (final d in deals) {
      (byDept[d.department] ??= []).add(d);
    }
    final shelves = tax.departments.where((d) => (byDept[d.slug]?.length ?? 0) > 0).toList()
      ..sort((a, b) => byDept[b.slug]!.length - byDept[a.slug]!.length);
    final t = Theme.of(context).textTheme;
    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      padding: const EdgeInsets.symmetric(horizontal: 16),
      gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
        maxCrossAxisExtent: 200,
        mainAxisSpacing: 10,
        crossAxisSpacing: 10,
        childAspectRatio: 1.55,
      ),
      itemCount: shelves.length,
      itemBuilder: (_, i) {
        final d = shelves[i];
        final list = byDept[d.slug]!;
        return Card(
          clipBehavior: Clip.antiAlias,
          child: InkWell(
            onTap: () => DepartmentPage.open(context, ref, d, from: 'home'),
            child: Padding(
              padding: const EdgeInsets.all(10),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text(d.icon, style: const TextStyle(fontSize: 22)),
                        const SizedBox(height: 4),
                        Text(d.name,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: t.titleSmall?.copyWith(fontWeight: FontWeight.w800, height: 1.15)),
                        Text('${list.length} deals', style: t.bodySmall?.copyWith(color: context.tones.muted)),
                      ],
                    ),
                  ),
                  SizedBox(width: 52, height: 52, child: ProductImage(list.first.imageUrl, radius: 12, padding: 4)),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}
