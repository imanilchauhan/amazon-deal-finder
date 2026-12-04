import 'package:deal_finder/services/links.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('links to our site carry app UTM tags; Amazon links are untouched', () {
    final u = Uri.parse(Links.fromApp('https://cartcrush.in/deals/x?a=1', campaign: 'about'));
    expect(u.queryParameters['utm_source'], 'cartcrush_app');
    expect(u.queryParameters['utm_medium'], 'app');
    expect(u.queryParameters['utm_campaign'], 'about');
    expect(u.queryParameters['a'], '1');
    expect(Links.fromApp('https://www.amazon.in/dp/B0?tag=cartcrush004-21', campaign: 'x'),
        'https://www.amazon.in/dp/B0?tag=cartcrush004-21');
  });
}
