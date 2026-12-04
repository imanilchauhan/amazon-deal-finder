/**
 * Buying guides added on 4 December 2026, aimed at searches CartCrush already appears for
 * (gifts under ₹500, jackets, diapers, speakers) and at December shopping.
 * Same rule as guides.ts: advice only, never a specific product price in the copy.
 */
import type { Guide } from "./guides";

const REVIEWED = "2026-12-04";

export const MORE_GUIDES: Guide[] = [
  {
    slug: "gifts-for-mom-under-500",
    title: "Gifts for Mom Under ₹500 – Thoughtful Ideas & Live Amazon Deals",
    h1: "Gifts for mom under ₹500",
    description:
      "Thoughtful gift ideas for your mother under ₹500, from jewellery and skincare to kitchen and home things she will use every day, with today's live Amazon India deals.",
    reviewed: REVIEWED,
    intro: [
      "A good gift for your mother does not have to be expensive. Under ₹500 you can find things she will actually use, from a pair of earrings or a soft stole to skincare, a handbag organiser or something that makes her kitchen easier. This guide sorts the ideas by what she enjoys and gives a few tips to make a small gift feel special. Below it are the deals under ₹500 for women that CartCrush has found on Amazon India right now.",
    ],
    sections: [
      {
        heading: "Ideas by what she enjoys",
        paras: [],
        points: [
          "Likes dressing up: oxidised or gold-plated earrings, a jhumka set, a bangle set, a printed stole or dupatta.",
          "Takes care of her skin: a moisturiser, sunscreen, lip care set or a hand cream for winter. Pick brands she already uses if you are unsure about her skin type.",
          "Runs the kitchen: steel water bottles, airtight containers, a vegetable chopper or a good knife set. Practical gifts are often the most used.",
          "Loves her home: cushion covers, a small indoor plant pot, a scented candle or a photo frame with a family picture.",
          "Always on the move: a sling bag, a wallet, a travel pouch for medicines or a compact umbrella.",
        ],
      },
      {
        heading: "How to make a budget gift feel special",
        paras: [
          "Add a handwritten note; it is often what she keeps longest. Pair a small item with something personal, such as a printed photo in the frame or her favourite sweets with the skincare set. If you are ordering online, check the delivery date before the occasion and keep the box unopened until you wrap it.",
        ],
      },
      {
        heading: "Things to check before you buy",
        paras: [
          "For jewellery, look for nickel-free or hypoallergenic in the description if she has sensitive skin. For skincare, check the expiry date in reviews and avoid strong fragrances if she has allergies. For clothing and bags, read the size and dimensions rather than relying on photos, and choose items with easy returns.",
        ],
      },
    ],
    faq: [
      {
        q: "What is a good last-minute gift for mom under ₹500?",
        a: "Jewellery, skincare and kitchen items usually arrive in one or two days in most cities and need no size. Check the delivery date on Amazon before you order.",
      },
      {
        q: "Is skincare a safe gift if I don't know her skin type?",
        a: "Choose gentle, everyday products such as a moisturiser, sunscreen or lip balm from a brand she already uses, and avoid strong actives or heavy fragrance.",
      },
      {
        q: "How do I make a cheap gift look premium?",
        a: "Wrap it well, add a handwritten note and pair it with something personal like a printed photo or her favourite sweets.",
      },
    ],
    match: { gender: ["women"], maxPrice: 500 },
    categoryHref: "/deals?for=women&max=500",
    categoryName: "all deals for women under ₹500",
    dealsHeading: "Deals for women under ₹500 right now",
  },
  {
    slug: "gifts-for-boys-under-500",
    title: "Gifts for Boys Under ₹500 – Toys, Games & Ideas by Age (Live Deals)",
    h1: "Gifts for boys under ₹500",
    description:
      "Gift ideas for boys under ₹500 by age, from remote-control cars and building sets to board games, sports gear and stationery, with safety tips and live Amazon India deals.",
    reviewed: REVIEWED,
    intro: [
      "Under ₹500 you can buy a gift a boy will genuinely enjoy, whether it is a birthday, a return gift or something for Christmas. The trick is matching the gift to his age: what delights a five-year-old bores a twelve-year-old. This guide gives ideas by age group and a few safety checks. Below it are the deals for kids and toys that CartCrush has found on Amazon India right now.",
    ],
    sections: [
      {
        heading: "Ideas by age",
        paras: [],
        points: [
          "Ages 3 to 5: big building blocks, pull-back or friction cars, a doctor or tool play set, picture books and colouring kits with chunky crayons.",
          "Ages 6 to 8: small remote-control cars, die-cast vehicle sets, simple board games, a cricket or football set, science and craft kits.",
          "Ages 9 to 12: puzzle cubes, card and strategy games, a skipping rope or badminton set, a sketching kit, a cool water bottle or lunch box for school.",
          "Teens: a gaming accessory such as a phone trigger or controller grip, earphones, a sling bag, a wallet or a watch with a sporty strap.",
        ],
      },
      {
        heading: "Safety and quality checks",
        paras: [
          "For young children, check the age mark on the box and avoid toys with small detachable parts or button batteries, which are dangerous if swallowed. Remote-control toys often need AA batteries that are not included, so add a pack to your order. Read recent reviews for complaints about breakage, because cheap plastic toys vary a lot in quality.",
        ],
      },
      {
        heading: "Return gifts on a budget",
        paras: [
          "If you are buying several return gifts for a party, pick one item that works across ages, such as puzzle cubes, stationery kits or small cars, and buy a multi-pack. It is usually cheaper per piece and easier to wrap.",
        ],
      },
    ],
    faq: [
      {
        q: "What is a good gift for a 7-year-old boy under ₹500?",
        a: "A small remote-control car, a die-cast car set, a simple board game or a cricket set are reliable choices at that age.",
      },
      {
        q: "Are cheap remote-control cars worth buying?",
        a: "For younger children, yes, as long as reviews mention they last. Check whether batteries are included and whether the car charges by USB.",
      },
    ],
    match: { department: ["toys-games", "baby", "sports-fitness-outdoors", "office-stationery", "fashion", "electronics"], gender: ["kids"], maxPrice: 500 },
    categoryHref: "/c/toys-games",
    categoryName: "all toys and games deals",
    dealsHeading: "Deals for kids under ₹500 right now",
  },
  {
    slug: "christmas-gifts-under-500",
    title: "Christmas Gifts Under ₹500 in India – Ideas for Everyone (Live Deals)",
    h1: "Christmas gifts under ₹500",
    description:
      "Christmas gift ideas under ₹500 for friends, colleagues, family and kids, Secret Santa tips, and today's live Amazon India deals, checked every few hours.",
    reviewed: REVIEWED,
    intro: [
      "Christmas gifting in India has grown well beyond churches and schools: offices run Secret Santa, friends swap small presents and kids expect something under the tree. Most of these gifts sit under ₹500. This guide has ideas for each person on your list, tips for Secret Santa, and a reminder about delivery dates. Below it are the deals under ₹500 that CartCrush has found on Amazon India right now.",
    ],
    sections: [
      {
        heading: "Ideas for everyone on your list",
        paras: [],
        points: [
          "Colleagues and Secret Santa: a desk organiser, a coffee mug, a notebook and pen set, a plant pot or a scented candle.",
          "Friends: a hoodie or beanie for winter, a phone stand, earphones, a bluetooth tracker or a board game for the group.",
          "Kids: remote-control cars, building sets, art kits, a Santa costume or Christmas decorations they can help hang.",
          "Family: a warm stole or muffler, a throw blanket, a dry-fruit box, a photo frame or a set of steel bottles.",
          "The house: fairy lights, a small tree, ornaments and table decor, which are cheapest in the first half of December.",
        ],
      },
      {
        heading: "Secret Santa tips",
        paras: [
          "Most office Secret Santas set a limit between ₹300 and ₹500. Pick something useful that does not need a size, such as desk items, a mug or a snack hamper, and avoid personal items like perfume unless you know the person well. Add a funny note to keep it light.",
        ],
      },
      {
        heading: "Order early",
        paras: [
          "Delivery slows in the last week before Christmas, especially outside the big cities. Order by around 18 December for gifts you need on the 24th or 25th, and check the delivery date shown on Amazon before you pay.",
        ],
      },
    ],
    faq: [
      {
        q: "What is a good Secret Santa gift under ₹500?",
        a: "Desk organisers, coffee mugs, notebooks, small plants and snack hampers work for almost anyone and need no size.",
      },
      {
        q: "When should I order Christmas gifts online in India?",
        a: "Aim for about a week before you need them, so around 18 December for Christmas Eve. Check the delivery date on Amazon before ordering.",
      },
    ],
    match: { maxPrice: 500, exclude: ["diaper", "refill", "detergent"] },
    categoryHref: "/deals?max=500",
    categoryName: "all deals under ₹500",
    dealsHeading: "Gift deals under ₹500 right now",
  },
  {
    slug: "mens-shoes-under-1000",
    title: "Men's Shoes Under ₹1,000 – Sneakers, Sports Shoes & Sandals (Live Deals)",
    h1: "Men's shoes under ₹1,000",
    description:
      "How to choose men's sneakers, sports shoes, sandals and slippers under ₹1,000: sole, upper, fit and size tips, plus live Amazon India footwear deals.",
    reviewed: REVIEWED,
    intro: [
      "Below ₹1,000 you can get a decent pair of everyday sneakers, running shoes for light workouts, or sandals and slippers that last a season or more. What separates a good budget pair from a bad one is the sole and the fit, not the logo. This guide explains what to check, and below it are the men's footwear deals under ₹1,000 that CartCrush has found on Amazon India right now.",
    ],
    sections: [
      {
        heading: "Pick the right type",
        paras: [],
        points: [
          "Casual sneakers: for college, office casual and daily wear. Canvas is light and breathable; synthetic leather is easier to wipe clean.",
          "Sports and running shoes: look for a cushioned EVA or phylon midsole and a mesh upper. Fine for walking, gym and light jogging; serious runners should budget more.",
          "Sandals and floaters: good for Indian summers and monsoon. Velcro straps let you adjust the fit.",
          "Slippers and flip-flops: choose a thick, soft sole for home and a grippy one for wet floors.",
        ],
      },
      {
        heading: "What to check in the listing",
        paras: [
          "Look at the sole material and thickness in the photos and reviews; a thin, hard sole wears out and hurts on long walks. A padded collar and tongue make a big difference to comfort. For monsoon, avoid suede and pick rubber soles with deep grooves.",
        ],
      },
      {
        heading: "Getting the size right",
        paras: [
          "Indian and UK sizes are the same, but brands fit differently. Measure your foot from heel to longest toe in centimetres and compare it with the brand's size chart. Reviews often say whether a shoe runs small or large. If you are between sizes, go up half or one size for sports shoes, and choose listings with free exchange.",
        ],
      },
    ],
    faq: [
      {
        q: "Are sports shoes under ₹1,000 good for running?",
        a: "They are fine for walking, gym and short, easy runs. For regular running of several kilometres, a better-cushioned shoe is worth the extra money.",
      },
      {
        q: "Is UK size the same as Indian size for shoes?",
        a: "Yes, most Indian brands use UK sizing, but fit varies by brand, so check the size chart in centimetres.",
      },
    ],
    match: { department: "fashion", category: "footwear", gender: ["men"], maxPrice: 1000 },
    categoryHref: "/c/fashion/footwear",
    categoryName: "all footwear deals",
    dealsHeading: "Men's footwear deals under ₹1,000 right now",
  },
  {
    slug: "womens-winter-wear-under-1000",
    title: "Women's Winter Wear Under ₹1,000 – Jackets, Sweaters, Shawls (Live Deals)",
    h1: "Women's winter wear under ₹1,000",
    description:
      "Warm, stylish women's winter wear under ₹1,000: jackets, sweaters, cardigans, shawls, stoles and thermals, with fabric and fit tips and live Amazon India deals.",
    reviewed: REVIEWED,
    intro: [
      "Staying warm and looking good in winter does not need a big budget. Under ₹1,000 you can find puffer and fleece jackets, sweaters and cardigans, hoodies, woollen shawls, stoles and thermals. This guide explains which pieces suit your city's winter, what fabrics to look for and how to layer with Indian and western wear. Below it are the women's winter deals under ₹1,000 that CartCrush has found on Amazon India right now.",
    ],
    sections: [
      {
        heading: "What to buy for your winter",
        paras: [],
        points: [
          "Mild winters (Mumbai, Pune, Bengaluru, Hyderabad): a cardigan, light hoodie or a stole for evenings is enough.",
          "Cold winters (Delhi NCR, Lucknow, Jaipur, Chandigarh): a padded or puffer jacket, a warm sweater and a thermal set for December and January.",
          "With kurtas and sarees: a long cardigan, a woollen shawl or a shrug layers well without hiding the outfit.",
          "Hill trips: thermals underneath, a fleece in the middle and a windproof jacket on top.",
        ],
      },
      {
        heading: "Fabrics and quality",
        paras: [
          "Acrylic and acrylic-wool blends are the most common under ₹1,000; they are warm and easy to wash but can pill, so read reviews for complaints about fluffing. Fleece-lined hoodies and sweatshirts are warmer than plain cotton. For shawls, real wool and pashmina blends are rare at this price, so treat 'pashmina' in a budget listing as a style rather than the fibre.",
        ],
      },
      {
        heading: "Fit and size",
        paras: [
          "Sizes vary a lot between brands. Compare the chest or bust measurement in the size chart with a top that fits you well, and size up for jackets you will wear over sweaters. Check the length too: cropped jackets look smart but keep you less warm.",
        ],
      },
    ],
    faq: [
      {
        q: "Is acrylic warm enough for a Delhi winter?",
        a: "An acrylic sweater under a padded jacket is warm enough for most days. On the coldest mornings add a thermal layer.",
      },
      {
        q: "What winter wear goes with kurtas and sarees?",
        a: "Long cardigans, shrugs and woollen shawls or stoles layer well over ethnic wear without hiding the outfit.",
      },
    ],
    match: {
      department: "fashion",
      gender: ["women"],
      include: ["jacket", "sweater", "sweatshirt", "hoodie", "cardigan", "shrug", "shawl", "stole", "thermal", "fleece", "pullover", "muffler", "poncho", "coat"],
      maxPrice: 1000,
    },
    categoryHref: "/c/fashion/clothing",
    categoryName: "all clothing deals",
    dealsHeading: "Women's winter wear deals under ₹1,000 right now",
  },
  {
    slug: "watches-under-1000",
    title: "Watches Under ₹1,000 for Men & Women – Analog, Digital & Smart (Live Deals)",
    h1: "Watches under ₹1,000",
    description:
      "How to choose a good watch under ₹1,000 for men or women: analog vs digital vs smartwatch, strap, water resistance and gifting tips, with live Amazon India deals.",
    reviewed: REVIEWED,
    intro: [
      "A watch under ₹1,000 makes a smart everyday accessory and a dependable gift. At this price you can choose a classic analog watch, a sporty digital one or a basic smartwatch or fitness band. This guide explains what each is good for and what to check in the listing. Below it are the watch deals under ₹1,000 that CartCrush has found on Amazon India right now.",
    ],
    sections: [
      {
        heading: "Analog, digital or smart?",
        paras: [],
        points: [
          "Analog: the best choice for office wear and gifting. Look for a metal case and a mineral glass face that resists scratches.",
          "Digital: light and tough, with alarms, a stopwatch and a backlight. Good for sports, school and college.",
          "Smartwatch or fitness band: shows notifications and counts steps. At this price expect basic features; health readings are estimates, not medical measurements.",
        ],
      },
      {
        heading: "What to check in the listing",
        paras: [
          "Water resistance is often marked in metres or ATM. Around 30 m (3 ATM) means splashes and rain only; do not shower or swim with it. For straps, silicone suits sports, leather looks formal but wears out with sweat, and metal lasts longest. For smartwatches, check battery life and whether the app works with your phone.",
        ],
      },
      {
        heading: "Gifting tips",
        paras: [
          "Watches are easy gifts because they need no clothing size, but check the case diameter: around 40 to 44 mm suits most men and 28 to 36 mm most women. Pick a listing that comes in a gift box, and check whether a warranty card is included.",
        ],
      },
    ],
    faq: [
      {
        q: "Are watches under ₹1,000 waterproof?",
        a: "Most are water resistant, not waterproof. A 30 m (3 ATM) rating handles rain and hand-washing but not showers or swimming.",
      },
      {
        q: "Is a smartwatch under ₹1,000 worth it?",
        a: "For notifications, time and step counting, yes. Treat heart-rate and other health readings as rough estimates.",
      },
    ],
    match: { department: ["fashion", "electronics"], include: ["watch", "smart band", "fitness band"], exclude: ["watch box", "watch strap", "watch winder"], maxPrice: 1000 },
    categoryHref: "/c/fashion/watches",
    categoryName: "all watch deals",
    dealsHeading: "Watch deals under ₹1,000 right now",
  },
  {
    slug: "baby-diaper-offers",
    title: "Baby Diaper Offers Today – How to Save on Pants & Taped Diapers (Live Deals)",
    h1: "Baby diaper offers: how to save on diapers",
    description:
      "How to save on baby diapers in India: pants vs taped, cost per diaper, size by weight, stocking up safely, and today's live Amazon India diaper offers.",
    reviewed: REVIEWED,
    intro: [
      "Diapers are one of the biggest regular costs with a baby, so a good offer really adds up. The catch is that the cheapest pack is not always the cheapest diaper, and buying too far ahead risks a pile of the wrong size. This guide explains how to compare offers properly and stock up without waste. Below it are the diaper and baby-care deals that CartCrush has found on Amazon India right now.",
    ],
    sections: [
      {
        heading: "Compare the price per diaper",
        paras: [
          "Packs come in very different counts, so divide the price by the number of diapers to compare. Bigger packs and subscribe-and-save options are usually cheaper per diaper. Check that the size and type are the same when you compare two offers.",
        ],
      },
      {
        heading: "Pants or taped?",
        paras: [],
        points: [
          "Taped diapers suit newborns and young babies who lie down for changes; they are easier to adjust and check.",
          "Pant-style diapers suit babies who roll, crawl and walk, because you can pull them on standing up.",
          "Many families use taped diapers for the first few months and switch to pants once the baby is active.",
        ],
      },
      {
        heading: "Size and stocking up",
        paras: [
          "Brands size diapers by the baby's weight, and the ranges overlap. Buy by weight, not age, and move up when you see leaks or red marks on the thighs or waist. Babies grow fast, so stock only one or two large packs of a size at a time, especially in the first year. Diapers do not expire quickly, but keep them sealed and dry.",
          "If your baby gets a rash, change diapers often, let the skin air out and use a barrier cream; if it does not improve, talk to your paediatrician. Do not switch brands in the middle of a rash unless the doctor suggests it.",
        ],
      },
    ],
    faq: [
      {
        q: "How do I know a diaper offer is actually good?",
        a: "Divide the price by the number of diapers in the pack and compare that per-diaper cost with the brand's usual price and with other pack sizes.",
      },
      {
        q: "When should I switch from taped diapers to pants?",
        a: "Most parents switch when the baby starts rolling or crawling and changes on the back become hard, often around six to nine months.",
      },
      {
        q: "How many diapers should I stock up on?",
        a: "One or two large packs of the current size is plenty, because babies outgrow sizes quickly.",
      },
    ],
    match: { department: "baby" },
    categoryHref: "/c/baby",
    categoryName: "all baby deals",
    dealsHeading: "Baby and diaper deals right now",
  },
  {
    slug: "bluetooth-speakers-earphones-under-1500",
    title: "Bluetooth Speakers & Earphones Under ₹1,500 – Buying Guide & Live Deals",
    h1: "Bluetooth speakers and earphones under ₹1,500",
    description:
      "How to choose a bluetooth speaker, earbuds, neckband or wired earphones under ₹1,500: sound, battery, waterproofing and call quality, plus live Amazon India audio deals.",
    reviewed: REVIEWED,
    intro: [
      "Under ₹1,500 you can buy a portable bluetooth speaker for the room or a trip, true wireless earbuds, a neckband or a pair of good wired earphones. Brands like boAt, Boult, Noise and JBL all compete at this price, so it pays to know what matters. This guide explains the differences and what to check. Below it are the audio deals that CartCrush has found on Amazon India right now.",
    ],
    sections: [
      {
        heading: "Which type suits you",
        paras: [],
        points: [
          "True wireless earbuds: no wires and pocket-sized. Check the total battery with the case and whether the case charges by USB-C.",
          "Neckband: longer battery life than earbuds at the same price and harder to lose. Good for commuting and long calls.",
          "Wired earphones: the best sound for the money and no charging. Check whether your phone has a 3.5 mm jack or needs a Type-C pair.",
          "Bluetooth speaker: for music at home, picnics and trips. A higher wattage is louder, but a good driver matters more than the number.",
        ],
      },
      {
        heading: "What to check in the listing",
        paras: [
          "Look for bluetooth 5.0 or newer for a stable connection, and a low-latency or gaming mode if you play games. For speakers and earbuds used outdoors or at the gym, an IPX4 rating or higher means splash and sweat resistance. For calls, read reviews about the microphone in noisy places, since claims like 'ENC' vary a lot in practice.",
        ],
      },
      {
        heading: "Battery claims",
        paras: [
          "Battery life is usually measured at half volume. Expect a little less in real use, especially at high volume. Fast charging, where a short charge gives a few hours of play, is worth having on earbuds and neckbands.",
        ],
      },
    ],
    faq: [
      {
        q: "Are earbuds under ₹1,500 good for calls?",
        a: "Many are fine in quiet rooms. For calls on the road or in busy offices, a neckband or earbuds with well-reviewed microphones work better.",
      },
      {
        q: "What does IPX4 mean on a speaker or earbuds?",
        a: "It means resistance to splashes and sweat. It is not waterproof; do not submerge the device.",
      },
    ],
    match: {
      department: ["electronics", "mobiles-tablets"],
      include: ["earbud", "earphone", "headphone", "headset", "neckband", "speaker", "soundbar", "tws"],
      maxPrice: 1500,
    },
    categoryHref: "/c/electronics",
    categoryName: "all electronics deals",
    dealsHeading: "Speaker and earphone deals under ₹1,500 right now",
  },
];
