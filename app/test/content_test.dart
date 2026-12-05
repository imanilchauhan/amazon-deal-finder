import 'package:deal_finder/data/catalog.dart';
import 'package:deal_finder/data/content.dart';
import 'package:flutter_test/flutter_test.dart';

import 'fixtures.dart';

void main() {
  test('a look only shows when every piece has a live price', () {
    final looks = Look.parse('{"looks":[{"slug":"a","who":"him","name":"A","occasion":"o","palette":["#ffffff"],'
        '"why":"w","tips":[],"items":[{"asin":"B01","role":"Shirt"},{"asin":"B02","role":"Pant"}]}]}');
    final both = Catalog.parse(catalogJson({'B01': entry(price: 400, mrp: 1000), 'B02': entry(price: 600, mrp: 1500)}));
    final r = resolveLooks(looks, both, now);
    expect(r.single.total, 1000);
    expect(r.single.save, 1500);
    final stale = Catalog.parse(catalogJson({
      'B01': entry(),
      'B02': entry(checked: now.subtract(const Duration(days: 2))),
    }));
    expect(resolveLooks(looks, stale, now), isEmpty);
  });

  test('a season runs on its India-time dates', () {
    final s = Season.parse('{"seasons":[{"slug":"x","name":"X","title":"t","subtitle":"s","start":"2026-11-26",'
        '"end":"2026-11-26","minDiscount":40,"path":"/x","color":"#000000"}]}').single;
    expect(s.runs(DateTime.utc(2026, 11, 25, 18, 31)), isTrue); // 00:01 on the 26th in India
    expect(s.runs(DateTime.utc(2026, 11, 26, 18, 31)), isFalse); // 00:01 on the 27th
  });

  test('guides parse with sections and FAQ', () {
    final g = Guide.parse('{"guides":[{"slug":"g","title":"T","description":"d","reviewed":"2026-11-14","intro":["i"],'
        '"sections":[{"heading":"h","paras":["p"],"points":["x"]}],"faq":[{"q":"q","a":"a"}],"asins":["B01"]}]}').single;
    expect(g.sections.single.points, ['x']);
    expect(g.faq.single.$1, 'q');
    expect(g.dealsHeading, 'Live deals');
  });
}
