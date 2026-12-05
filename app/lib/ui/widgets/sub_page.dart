import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/providers.dart';
import '../glass.dart';
import '../theme.dart';

/// A pushed screen: the solid top bar, the colour field, and a scroll view of [slivers].
/// [webUrl] adds an "open on the website" button.
class SubPage extends ConsumerWidget {
  const SubPage({super.key, required this.title, required this.slivers, this.webUrl, this.screen = 'page'});
  final String title;
  final List<Widget> slivers;
  final String? webUrl;
  final String screen;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      extendBodyBehindAppBar: true,
      appBar: GlassAppBar(
        title: Text(title),
        actions: [
          if (webUrl != null)
            Padding(
              padding: const EdgeInsets.only(right: 12),
              child: GlassIconButton(
                size: 40,
                tooltip: 'Open on the website',
                icon: Icons.public,
                onPressed: () {
                  ref.read(analyticsProvider).openWebsite(webUrl!, from: screen);
                  ref.read(linksProvider).openSite(webUrl!, campaign: screen);
                },
              ),
            ),
        ],
      ),
      body: GlassBackdrop(
        child: CustomScrollView(slivers: [const GlassTopGap(extra: 4), ...slivers, const GlassBottomGap()]),
      ),
    );
  }
}

/// Big page heading with an optional line under it.
class PageIntro extends StatelessWidget {
  const PageIntro(this.title, {super.key, this.body, this.kicker});
  final String title;
  final String? body;
  final String? kicker;

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).textTheme;
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (kicker != null) ...[
            Text(kicker!.toUpperCase(),
                style: t.labelSmall?.copyWith(color: Brand.coral, fontWeight: FontWeight.w800, letterSpacing: 1)),
            const SizedBox(height: 6),
          ],
          Text(title, style: t.headlineSmall?.copyWith(fontWeight: FontWeight.w800, letterSpacing: -0.4, height: 1.15)),
          if (body != null) ...[
            const SizedBox(height: 8),
            Text(body!, style: TextStyle(color: context.tones.muted, height: 1.4)),
          ],
        ],
      ),
    );
  }
}

/// Small red "NEW" pill, like the website's menu.
class NewBadge extends StatelessWidget {
  const NewBadge({super.key});
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
        decoration: BoxDecoration(color: Brand.coral, borderRadius: BorderRadius.circular(6)),
        child: const Text('NEW',
            style: TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.w900, letterSpacing: 0.4)),
      );
}

/// Section title with a NEW pill and an optional "See all".
class NewSectionTitle extends StatelessWidget {
  const NewSectionTitle(this.title, {super.key, this.isNew = false, this.action, this.onAction});
  final String title;
  final bool isNew;
  final String? action;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 24, 12, 10),
      child: Row(
        children: [
          Expanded(
            child: Row(children: [
              Flexible(
                child: Text(title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style:
                        Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800, letterSpacing: -0.3)),
              ),
              if (isNew) ...[const SizedBox(width: 8), const NewBadge()],
            ]),
          ),
          if (action != null) TextButton(onPressed: onAction, child: Text(action!)),
        ],
      ),
    );
  }
}
