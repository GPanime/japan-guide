"""Places known for autumn leaves. Cards listed in CARDS get the "Autumn leaves" filter tag (data.py adds it).

CARDS[area]: {card name (as in data.py): (forecast spot, note)}. The second value said whether a trip-time forecast was for that
exact place or estimated from a nearby spot; only the card names matter now.

Until v2.0 this file also held the 2026 forecast (Weathernews and tenki.jp dates, our stay days, verdicts), drawn as a
timeline in every tab. The general guide has no forecast. The last version with it is the archive/trip-2026 branch;
WN_IDS (Weathernews spot ids) is kept for source/tools/leaves_weathernews.py, in case a forecast is wanted for a future trip.
"""

WN_IDS = {"Tōfuku-ji": 26111, "Kiyomizu-dera": 26112, "Arashiyama": 26101, "Jōjakkō-ji": 26134, "Ryōan-ji": 26131, "Kyoto Gyoen ginkgo trees": 26140,
          "Ōhara Sanzen-in": 26103, "Nanzen-ji": 26105, "Enkōji": 26114, "Eikandō": 26120, "Byōdō-in, Uji": 26136, "Kōshō-ji, Uji": 26155,
          "Uji River gorge": 26173, "Koyasan": 26503, "Enryaku-ji, Mount Hiei": 26104, "Kyorinbo": 26021, "Koto Sanzan (Hyakusai-ji)": 26008,
          "Eigen-ji": 26001, "Hiyoshi Taisha, Sakamoto": 26003, "Genkyū-en, Hikone Castle": 26107, "Osaka Castle Park": 26207, "Minoo Park": 26202,
          "Katsuo-ji, Minoh": 26222, "Expo '70 Commemorative Park": 26205, "Kumano Nachi Taisha": 26513, "Kozagawa gorge": 26512,
          "Negoro-ji": 26504, "Momijidani garden, Wakayama Castle": 26514, "Nara Park": 26402, "Hase-dera": 26403, "Shōryaku-ji": 26410,
          "Chōgaku-ji": 26411, "Murō-ji": 26422}

CARDS = {
    "osaka": {"Osaka Castle": ("Osaka Castle Park", False)},
    "wakayama": {"Wakayama Castle": ("Momijidani garden, Wakayama Castle", False), "Koyasan": ("Koyasan", False)},
    "kyoto": {
        "Mount Hiei": ("Enryaku-ji, Mount Hiei", False),
        "Kurama Onsen": ("Ōhara Sanzen-in", "Ōhara, also in the northern hills"),
        "Jōjakkō-ji": ("Jōjakkō-ji", False),
        "Daihikaku Senkō-ji": ("Arashiyama", "Arashiyama"),
        "Arashiyama Yusai-Tei": ("Arashiyama", "Arashiyama"),
        "Togetsukyō Bridge": ("Arashiyama", "Arashiyama"),
        "Arashiyama Park Nakanoshima": ("Arashiyama", "Arashiyama"),
        "Seiryōji (Saga Shakadō)": ("Jōjakkō-ji", "Jōjakkō-ji nearby"),
        "Gohodo Benzaiten": ("Jōjakkō-ji", "Jōjakkō-ji nearby"),
        "Enrian": ("Jōjakkō-ji", "Jōjakkō-ji nearby"),
        "Former Chikurin-in": ("Hiyoshi Taisha, Sakamoto", "Hiyoshi Taisha next door"),
        "Enkōji": ("Enkōji", False),
        "Tōfuku-ji": ("Tōfuku-ji", False),
        "Nanzen-ji": ("Nanzen-ji", False),
        "Ginkaku-ji": ("Eikandō", "Eikandō, on the same hillside"),
        "Anraku-ji": ("Eikandō", "Eikandō, on the same hillside"),
        "Kiyomizu-dera": ("Kiyomizu-dera", False),
        "Honnō-ji": ("Kyoto Gyoen ginkgo trees", "the ginkgo trees at Kyoto Gyoen"),
        "Kinkaku-ji": ("Ryōan-ji", "Ryōan-ji nearby"),
        "Kōshō-ji": ("Kōshō-ji, Uji", False),
        "Ujikami Shrine": ("Byōdō-in, Uji", "Byōdō-in, across the river"),
        "Momiji-dani trail": ("Uji River gorge", "the Uji River gorge"),
        "Amagase Bridge": ("Uji River gorge", "the Uji River gorge"),
        "Shimogamo Shrine": ("Shimogamo Shrine", False),
        "Tadasu-no-Mori Forest": ("Shimogamo Shrine", "Shimogamo Shrine, in the same forest"),
        "Kawai Shrine": ("Shimogamo Shrine", "Shimogamo Shrine next door"),
        "Old Mitsui Family Villa": ("Shimogamo Shrine", "Shimogamo Shrine nearby"),
    },
    "nara": {"Kaminonegi-michi Trail": ("Nara Park", "Nara Park, right next to it")},
    "shiga": {"Hikone Castle": ("Genkyū-en, Hikone Castle", False), "Kyorinbo": ("Kyorinbo", False),
              "Keisokuji": ("Keisokuji", False), "Shakudoji": ("Keisokuji", "Keisokuji next door"),
              "Yoshirou Shrine": ("Keisokuji", "Keisokuji nearby"), "Kamisaki Shrine": ("Keisokuji", "Keisokuji nearby")},
}
