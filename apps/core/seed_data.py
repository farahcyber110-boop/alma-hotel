"""Fictional demo content from docs/CONTENT.md. Contact details come from .env, not from here."""

_CANCEL_EN = (
    "Cancellation: contact the hotel by phone before the scheduled arrival date. Authorized staff "
    "process free cancellation and release inventory. Simulated online paid reservations receive "
    "a full simulated refund; unpaid reservations require no refund. Cancellation is not available "
    "on or after the scheduled arrival date. If you already paid at the hotel, the hotel handles "
    "your refund directly. This demo application does not transfer money."
)
_CANCEL_AR = (
    "الإلغاء: يُرجى التواصل مع الفندق هاتفيًا قبل تاريخ الوصول المحدد. يتولى الموظفون المخوّلون "
    "إلغاء الحجز مجانًا وإتاحة الغرفة من جديد. تحصل الحجوزات المدفوعة إلكترونيًا بشكل تجريبي على "
    "استرداد تجريبي كامل، ولا يلزم أي استرداد للحجوزات غير المدفوعة. لا يمكن إلغاء الحجز في يوم "
    "الوصول المحدد أو بعده. إذا كنت قد دفعت في الفندق، يتولى الفندق ردّ المبلغ إليك مباشرةً. هذا "
    "التطبيق التجريبي لا يحوّل أي أموال."
)

# Demo wording only. The owner reviews both languages before any public release (D7).
TERMS_EN = "\n\n".join(
    [
        "Demo terms for a fictional hotel project. This is not a legal contract.",
        "Reservations: one room per reservation; the selected dates, guest count and room must be "
        "valid. Availability is checked again at confirmation; a room is not held until "
        "confirmation.",
        "Price: the confirmed price is shown in JOD, with any eligible offer. One discount per "
        "booking; no unapproved additional fees.",
        "Payment: Pay at Hotel is due at the property; simulated online payment is a demo only and "
        "no real funds or cards are processed.",
        _CANCEL_EN,
        "Special requests are optional and not guaranteed. Only accommodation is booked; other "
        "hotel services are informational.",
        "Contact: the supplied contact information is shown in Help & Contact.",
    ]
)
TERMS_AR = "\n\n".join(
    [
        "شروط تجريبية لمشروع فندق خيالي. هذا النص ليس عقدًا قانونيًا.",
        "الحجوزات: غرفة واحدة لكل حجز، ويجب أن تكون التواريخ وعدد الضيوف والغرفة المختارة صالحة. "
        "يُعاد التحقق من التوفر عند التأكيد، ولا تُحجز أي غرفة قبل التأكيد.",
        "السعر: يُعرض السعر المؤكد بالدينار الأردني مع أي عرض مؤهل. خصم واحد لكل حجز، ولا توجد "
        "رسوم إضافية غير معتمدة.",
        "الدفع: الدفع في الفندق يُستحق في مقر الفندق، أما الدفع الإلكتروني التجريبي فهو محاكاة فقط "
        "ولا تُعالَج أي أموال أو بطاقات حقيقية.",
        _CANCEL_AR,
        "الطلبات الخاصة اختيارية وغير مضمونة. يشمل الحجز الإقامة فقط، أما خدمات الفندق الأخرى فهي "
        "للتعريف.",
        "التواصل: تظهر معلومات التواصل في صفحة المساعدة والتواصل.",
    ]
)
PRIVACY_EN = "\n\n".join(
    [
        "Demo privacy notice for a fictional hotel project.",
        "Account/contact details and booking details are collected solely to operate the demo "
        "reservation and account-management functions; passwords are stored in hashed form, not "
        "plaintext.",
        "No real card number/CVV, passport/ID or live location is requested.",
        "Your booking details are visible to you and to authorized hotel staff who need them to "
        "manage your reservation. Your confirmation PDF can be opened only from your own account. "
        "For privacy inquiries, contact the hotel.",
        "Session and language cookies support sign-in and your language preference.",
    ]
)
PRIVACY_AR = "\n\n".join(
    [
        "إشعار خصوصية تجريبي لمشروع فندق خيالي.",
        "تُجمع بيانات الحساب والتواصل وتفاصيل الحجز فقط لتشغيل وظائف الحجز وإدارة الحساب في هذا "
        "التطبيق التجريبي، وتُخزَّن كلمات المرور بصيغة مُجزّأة وليست كنص صريح.",
        "لا يُطلب رقم بطاقة حقيقي أو رمز التحقق أو جواز السفر أو الهوية أو موقعك المباشر.",
        "تظهر تفاصيل حجزك لك ولموظفي الفندق المخوّلين الذين يحتاجون إليها لإدارة الحجز. ولا يمكن "
        "فتح ملف تأكيد الحجز (PDF) إلا من حسابك. للاستفسارات المتعلقة بالخصوصية، يُرجى التواصل مع "
        "الفندق.",
        "تدعم ملفات تعريف الارتباط الخاصة بالجلسة واللغة تسجيل الدخول وتفضيل اللغة.",
    ]
)

PROFILE = {
    "name_en": "ALMA Hotel Amman",
    "name_ar": "فندق ألمى عمّان",
    "description_en": "A fictional boutique hotel used to demonstrate direct room booking.",
    "description_ar": "فندق بوتيكي خيالي يُستخدم لعرض تجربة حجز الغرف المباشر.",
    "address_en": "Amman, Jordan",
    "address_ar": "عمّان، الأردن",
    "terms_en": TERMS_EN,
    "terms_ar": TERMS_AR,
    "terms_version": 1,
    "privacy_en": PRIVACY_EN,
    "privacy_ar": PRIVACY_AR,
}


def _amenity(title_en, title_ar, icon, featured=False, description_en="", description_ar=""):
    return {
        "title_en": title_en,
        "title_ar": title_ar,
        "icon": icon,
        "is_featured": featured,
        "description_en": description_en,
        "description_ar": description_ar,
    }


AMENITIES = {
    "wifi": _amenity("Wi-Fi", "واي فاي", "wifi"),
    "air": _amenity("Air conditioning", "تكييف", "air-vent"),
    "bath": _amenity("Private bathroom", "حمّام خاص", "bath"),
    "city": _amenity("City view", "إطلالة على المدينة", "building-2"),
    "seating": _amenity("Seating area", "ركن جلوس", "armchair"),
    # Home page information only: no booking, price or opening hours.
    "restaurant": _amenity(
        "Signature Restaurant",
        "مطعم ألمى",
        "utensils",
        True,
        "A refined dining experience featuring local and international cuisine, "
        "with stunning views of Amman.",
        "تجربة طعام راقية تجمع بين الأطباق المحلية والعالمية، مع إطلالة خلّابة على مدينة عمّان.",
    ),
    "spa": _amenity(
        "Spa & Bath",
        "السبا والحمّام",
        "flower-2",
        True,
        "A peaceful space to relax, refresh, and enjoy a moment of calm.",
        "مساحة هادئة للاسترخاء وتجديد النشاط والاستمتاع بلحظات من الراحة.",
    ),
    "lounge": _amenity(
        "ALMA Lounge",
        "لاونج ألمى",
        "coffee",
        True,
        "A welcoming space to meet, connect, and enjoy a coffee in an elegant atmosphere.",
        "مساحة تجمع بين الأناقة والراحة، مثالية للقاءات وتبادل الأحاديث والاستمتاع بالقهوة.",
    ),
}

ROOM_TYPES = [
    {
        "slug": "classic-room",
        "name_en": "Classic Room",
        "name_ar": "غرفة كلاسيك",
        "description_en": "A calm, warm room for one or two guests.",
        "description_ar": "غرفة هادئة ودافئة لضيف أو ضيفين.",
        "bed_en": "King bed",
        "bed_ar": "سرير كينغ",
        "view_en": "City view",
        "view_ar": "إطلالة على المدينة",
        "nightly_price": "85.000",
        "max_guests": 2,
        "area_sqm": 32,
        "amenities": ["wifi", "air", "bath", "city"],
        "room_numbers": range(101, 111),
    },
    {
        "slug": "premium-room",
        "name_en": "Premium Room",
        "name_ar": "غرفة بريميوم",
        "description_en": "More space with a seating area for up to three guests.",
        "description_ar": "مساحة أوسع مع ركن جلوس تتسع حتى ثلاثة ضيوف.",
        "bed_en": "King bed",
        "bed_ar": "سرير كينغ",
        "view_en": "City view",
        "view_ar": "إطلالة على المدينة",
        "nightly_price": "120.000",
        "max_guests": 3,
        "area_sqm": 45,
        "amenities": ["wifi", "air", "bath", "city", "seating"],
        "room_numbers": range(201, 207),
    },
    {
        "slug": "alma-suite",
        "name_en": "ALMA Suite",
        "name_ar": "جناح ألمى",
        "description_en": "A generous suite with a separate seating area for up to four guests.",
        "description_ar": "جناح فسيح مع ركن جلوس مستقل يتسع حتى أربعة ضيوف.",
        "bed_en": "King bed",
        "bed_ar": "سرير كينغ",
        "view_en": "City view",
        "view_ar": "إطلالة على المدينة",
        "nightly_price": "180.000",
        "max_guests": 4,
        "area_sqm": 75,
        "amenities": ["wifi", "air", "bath", "city", "seating"],
        "room_numbers": range(301, 304),
    },
]

# Tie-break order (D2): Suite Escape, Stay Longer, Book Early. Validity is left open.
OFFERS = [
    {
        "slug": "suite-escape",
        "title_en": "Suite Escape",
        "title_ar": "إقامة في جناح ألمى",
        "description_en": "Save 10% on the ALMA Suite.",
        "description_ar": "وفّر 10% على جناح ألمى.",
        "discount_pct": "10",
        "priority": 1,
        "applies_to_all_rooms": False,
        "room_types": ["alma-suite"],
    },
    {
        "slug": "stay-longer",
        "title_en": "Stay Longer",
        "title_ar": "أقم مدة أطول",
        "description_en": "Save 15% when you stay at least 4 nights.",
        "description_ar": "وفّر 15% عند الإقامة 4 ليالٍ على الأقل.",
        "discount_pct": "15",
        "minimum_nights": 4,
        "priority": 2,
        "applies_to_all_rooms": True,
    },
    {
        "slug": "book-early",
        "title_en": "Book Early & Save",
        "title_ar": "احجز مبكرًا ووفّر",
        "description_en": "Save 10% when you book at least 14 days before arrival.",
        "description_ar": "وفّر 10% عند الحجز قبل 14 يومًا على الأقل من الوصول.",
        "discount_pct": "10",
        "advance_days": 14,
        "priority": 3,
        "applies_to_all_rooms": True,
    },
]


# Photos in static/images/, made by scripts/optimize_photos.py. The first of each room is the cover.
ROOM_PHOTOS = {
    "classic-room": [
        (
            "deluxe-01",
            "Classic Room with a king bed and city view",
            "غرفة كلاسيك بسرير كينغ وإطلالة على المدينة",
        ),
        (
            "deluxe-02",
            "Armchair by the window in the Classic Room",
            "كرسي بذراعين قرب النافذة في غرفة كلاسيك",
        ),
        ("deluxe-03", "Classic Room bathroom with walk-in shower", "حمّام غرفة كلاسيك مع دش مفتوح"),
    ],
    "premium-room": [
        (
            "executive-01",
            "Premium Room with a king bed, seating area and desk",
            "غرفة بريميوم بسرير كينغ وركن جلوس ومكتب",
        ),
        (
            "executive-02",
            "Seating area and desk in the Premium Room",
            "ركن الجلوس والمكتب في غرفة بريميوم",
        ),
        (
            "executive-03",
            "Premium Room bathroom with walk-in shower",
            "حمّام غرفة بريميوم مع دش مفتوح",
        ),
    ],
    "alma-suite": [
        (
            "suite-01",
            "ALMA Suite bedroom and separate living room",
            "غرفة النوم وغرفة المعيشة المنفصلة في جناح ألمى",
        ),
        (
            "suite-02",
            "ALMA Suite living room with city view",
            "غرفة معيشة جناح ألمى بإطلالة على المدينة",
        ),
        ("suite-03", "ALMA Suite bathroom with walk-in shower", "حمّام جناح ألمى مع دش مفتوح"),
    ],
}
OFFER_PHOTOS = {
    "book-early": "offer-book-early",
    "stay-longer": "offer-stay-longer",
    "suite-escape": "offer-suite-escape",
}
AMENITY_PHOTOS = {
    "restaurant": "experience-restaurant",
    "spa": "experience-spa-bath",
    "lounge": "experience-lounge",
}
