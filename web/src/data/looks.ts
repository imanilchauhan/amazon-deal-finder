/** Shirt + pant colour combos ("Looks"). Each piece is a real Amazon product, kept in the
 * Firestore collection "looks" so the backend re-checks its price every few hours (kept even at
 * full price). A look only shows when every piece has a live price. */
export type Who = "him" | "her" | "couple";
export type Look = {
  slug: string;
  who: Who;
  name: string;
  occasion: string;
  palette: string[];
  why: string;
  tips: string[];
  items: { asin: string; role: string }[];
};

const W = "#ffffff";
export const LOOKS: Look[] = [
  { slug: "white-navy", who: "him", name: "White + Navy", occasion: "Office classic", palette: [W, "#1f2a44"],
    why: "A crisp white shirt over navy trousers looks sharp in any office and in every photo.",
    tips: ["Tuck the shirt in and add a brown belt", "Brown or black formal shoes both work", "Roll the sleeves twice for after-office"],
    items: [{ asin: "B097MS4ZCV", role: "Shirt" }, { asin: "B0BDLW79VS", role: "Pant" }] },
  { slug: "white-blue-denim", who: "her", name: "White + Blue denim", occasion: "Everyday classic", palette: [W, "#4f6f9a"],
    why: "A textured white shirt-top with wide-leg blue jeans: the jeans-and-a-nice-top look that works from college to brunch.",
    tips: ["Front-tuck the top into the jeans", "Sneakers for day, block heels for evening", "Add hoops and a sling bag"],
    items: [{ asin: "B0F8BN2BDQ", role: "Top" }, { asin: "B0FM4JKGSW", role: "Jeans" }] },
  { slug: "light-blue-beige", who: "him", name: "Light blue + Beige", occasion: "Weekend smart casual", palette: ["#a9cbe8", "#d6c09a"],
    why: "Soft blue against warm beige is easy on the eye and suits every skin tone.",
    tips: ["Wear it untucked, sleeves as they are", "White sneakers keep it fresh", "Add sunglasses for a day out"],
    items: [{ asin: "B0F8BTVSZ1", role: "Shirt" }, { asin: "B08B3Z6B4Q", role: "Pant" }] },
  { slug: "lavender-black", who: "her", name: "Lavender + Black", occasion: "Office to evening", palette: ["#cdb8e8", "#16181d"],
    why: "A lavender shirt tucked into black high-waist wide-legs: soft colour, sharp shape.",
    tips: ["Tuck it in and add a slim belt", "Pointed flats or block heels", "Gold studs keep it work-ready"],
    items: [{ asin: "B0D796QRH6", role: "Shirt" }, { asin: "B0GZGNNQN2", role: "Pant" }] },
  { slug: "black-khaki", who: "him", name: "Black + Khaki", occasion: "Evening out", palette: ["#16181d", "#c4a77a"],
    why: "A black overshirt on khaki chinos: high contrast, zero effort.",
    tips: ["Wear it open over a white tee", "Cuff the chinos once at the ankle", "White or tan sneakers finish it"],
    items: [{ asin: "B0FXS7QNLH", role: "Shirt" }, { asin: "B0HDD74PTN", role: "Pant" }] },
  { slug: "black-light-denim", who: "her", name: "Black + Light denim", occasion: "College & café", palette: ["#16181d", "#a9c1dc"],
    why: "A fitted black puff-sleeve top balances relaxed light-wash wide jeans.",
    tips: ["Keep the top fitted, the jeans loose", "Chunky sneakers or flats", "A denim or tan tote bag"],
    items: [{ asin: "B0CG9HQYWL", role: "Top" }, { asin: "B0FM4DD3CC", role: "Jeans" }] },
  { slug: "wine-light-denim", who: "her", name: "Wine + Light denim", occasion: "Winter campus", palette: ["#7a1634", "#a9c1dc"],
    why: "A wine cardigan over light-wash wide-leg jeans: rich colour up top, relaxed denim below.",
    tips: ["Layer it over a white tee", "White sneakers keep it easy", "Add a tote for college"],
    items: [{ asin: "B09J2BRCNG", role: "Cardigan" }, { asin: "B0FM4DD3CC", role: "Jeans" }] },
  { slug: "camel-black", who: "her", name: "Camel + Black", occasion: "Winter office", palette: ["#c4a06e", "#16181d"],
    why: "A camel cardigan with black wide-legs is the warm, polished winter office look.",
    tips: ["Button it up and tuck in a white tee", "Loafers or ankle boots", "Gold studs and a black bag"],
    items: [{ asin: "B09J2D4BVM", role: "Cardigan" }, { asin: "B0GZGNNQN2", role: "Jeans" }] },
  { slug: "navy-blue-denim", who: "her", name: "Navy + Blue denim", occasion: "Weekend street style", palette: ["#1f2a44", "#4f6f9a"],
    why: "A navy graphic hoodie with baggy blue jeans: comfy, cool and very weekend.",
    tips: ["White sneakers finish it", "Try a half-tuck at the front", "Add a cap or a sling bag"],
    items: [{ asin: "B0HNK3STHF", role: "Hoodie" }, { asin: "B0FM4JKGSW", role: "Jeans" }] },
  { slug: "olive-black-her", who: "her", name: "Olive + Black", occasion: "Winter outing", palette: ["#556432", "#16181d"],
    why: "An olive sherpa bomber over black wide-legs keeps you warm and looks put-together.",
    tips: ["Wear the jacket open over a white top", "Chunky sneakers or boots", "A black crossbody bag"],
    items: [{ asin: "B0HPR2RSS9", role: "Jacket" }, { asin: "B0GZGNNQN2", role: "Jeans" }] },
  { slug: "blush-black", who: "her", name: "Blush pink + Black", occasion: "Night out", palette: ["#e8b6be", "#16181d"],
    why: "A blush puffer softens all-black jeans: cosy for winter nights, still dressy.",
    tips: ["Black boots tie it together", "Keep the inner top black", "Small hoops and a mini bag"],
    items: [{ asin: "B0CHZ4JTTW", role: "Jacket" }, { asin: "B0GZGNNQN2", role: "Jeans" }] },
  { slug: "olive-black", who: "him", name: "Olive + Black", occasion: "Winter casual", palette: ["#4b5320", "#16181d"],
    why: "An olive henley with black jeans: earthy on top, sleek below. Your cold-weather go-to.",
    tips: ["Push the sleeves up a little", "Black or white sneakers both work", "Layer a jacket on colder evenings"],
    items: [{ asin: "B0HG4Y1NTZ", role: "Top" }, { asin: "B07DFPCD93", role: "Pant" }] },
  { slug: "pink-navy", who: "him", name: "Pink + Navy", occasion: "Date night", palette: ["#f2a6b8", "#1f2a44"],
    why: "Pink stripes with navy chinos look confident without trying too hard.",
    tips: ["Tuck it in for dinner, untuck for drinks", "Brown loafers or white sneakers", "A brown watch strap ties it together"],
    items: [{ asin: "B0CBX53QJV", role: "Shirt" }, { asin: "B07CYVR64H", role: "Pant" }] },
];

export const LOOK_ASINS = [...new Set(LOOKS.flatMap((l) => l.items.map((i) => i.asin)))];
