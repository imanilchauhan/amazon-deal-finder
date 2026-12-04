import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/config.dart';
import '../logic/format.dart';
import '../models/deal.dart';

/// Opening and sharing links. Amazon's rules for apps: open Amazon in the Amazon app or the
/// browser, never inside the app (no WebView).
class Links {
  const Links();

  Future<bool> openExternal(String url) =>
      launchUrl(Uri.parse(url), mode: LaunchMode.externalApplication);

  /// Our own site, tagged so the website's Google Analytics shows these visits came from the app.
  static String fromApp(String url, {required String campaign, String source = 'cartcrush_app', String medium = 'app'}) {
    final u = Uri.parse(url);
    if (!url.startsWith(AppConfig.siteUrl)) return url;
    return u.replace(queryParameters: {
      ...u.queryParameters,
      'utm_source': source,
      'utm_medium': medium,
      'utm_campaign': campaign,
    }).toString();
  }

  Future<bool> openSite(String url, {required String campaign}) => openExternal(fromApp(url, campaign: campaign));

  Future<bool> email(String to, String subject) =>
      launchUrl(Uri(scheme: 'mailto', path: to, queryParameters: {'subject': subject}));

  /// Shares our deal page (not a bare Amazon link), with the disclosure.
  Future<void> shareDeal(Deal d, {required bool showPrice}) async {
    final price = showPrice ? ' at ${money(d.price, d.currency)} (${d.discountPct}% off)' : '';
    await SharePlus.instance.share(ShareParams(
      text: '${d.shortTitle}$price\n${fromApp(d.pageUrl, campaign: 'deal_share', source: 'app_share', medium: 'share')}\n#ad',
      subject: d.shortTitle,
    ));
  }
}
