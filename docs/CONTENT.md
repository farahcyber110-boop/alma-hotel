# Content and seed data (demo project)

## Hotel profile
- Brand: ALMA Hotel Amman / ألمى
- Location display: Amman, Jordan / عمّان، الأردن
- Phone display: +962 78 819 5186 ; canonical tel link: tel:+962788195186
- Email: farahabusaleem9@gmail.com ; mailto:farahabusaleem9@gmail.com
- Map link: https://maps.app.goo.gl/nUCKAFxF8Je7phJz5
- Home heading (exact): A Stay to remember
- Home subtitle (exact): Where peaceful stays become unforgettable memories in Amman.
- Suggested Arabic localization: إقامة تبقى في الذاكرة / حيث تتحول الإقامات الهادئة إلى ذكريات لا تُنسى في عمّان.
- No check-in/check-out hours, reception hours or unverified street address. Direct map link was supplied by the owner; exact map destination has not been independently verified.
- Phone/email are provided for this project. Confirm that the owner wants these personal contact details publicly visible before publishing demo/repo; keep them admin-editable and out of public test fixtures until confirmed. Contact email is not necessarily the SMTP sender/account.
- Marketing only: Signature Restaurant, Spa & Bath, ALMA Lounge (owner-approved 2026-12-30). Descriptive information and illustrative hotel imagery; no additional bookings, prices, or claims of operating hours.

## Illustrative seed inventory
| Room type | Arabic | Rate JOD/night | Capacity | Size | Physical rooms |
|---|---|---:|---:|---:|---|
| Classic Room | غرفة كلاسيك | 85.000 | 2 | 32 m² | 101–110 (10) |
| Premium Room | غرفة بريميوم | 120.000 | 3 | 45 m² | 201–206 (6) |
| ALMA Suite | جناح ألمى | 180.000 | 4 | 75 m² | 301–303 (3) |

Bed/view descriptions and amenities must align with chosen demonstration photographs and be clearly fictional content. Suggested amenities Wi-Fi, air conditioning, private bathroom, king bed (bed type as field), city view, seating area (where appropriate). Use a cover plus at least two coherent gallery photos per type if available; do not present different hotels as verified ALMA rooms. Create/reuse permitted local imagery and optimized images; references are mockups, not source photos. Seed data script must be repeatable and not wipe real records.

## Initial offers
Book Early & Save (احجز مبكرًا ووفّر), 10%, at least 14 days before arrival, all room types.
Stay Longer (أقم مدة أطول), 15%, at least 4 nights, all room types.
Suite Escape (إقامة في جناح ألمى), 10%, suite only.
Keep offer validity configurable rather than fixed historic dates that expire before demo. Discounts apply with both methods, no stacking, see BUSINESS_RULES.md.

## Draft FAQ (functional content, translate EN/AR)
- How can I cancel my booking? Contact the hotel by the listed phone number with the booking reference. Authorized staff can cancel for free before the arrival date.
- What payment methods are accepted? Pay at the Hotel or simulated online payment for this demonstration. No real online charges.
- How can I access my booking confirmation? Sign in, open My Stays, select your reservation and use Share Confirmation. If sharing is unsupported the PDF downloads.
- How do special offers work? Offers apply when all room/date requirements are met, with either payment method. One offer per reservation.

## Draft policy content — owner review required, demo language only
Not a legal-compliance certification or a finalized hotel contract. Do not claim legal compliance without review; confirm wording before public deployment. Translate approved wording fully to Arabic.

Terms & Conditions:
- Reservations: one room per reservation; the selected dates, guest count and room must be valid. Availability is checked again at confirmation; a room is not held until confirmation.
- Price: the confirmed price is shown in JOD, with any eligible offer. One discount per booking; no unapproved additional fees.
- Payment: Pay at Hotel is due at the property; simulated online payment is a demo only and no real funds or cards are processed.
- Cancellation: contact the hotel by phone before the scheduled arrival date. Authorized staff process free cancellation and release inventory. Simulated online paid reservations receive a full simulated refund; unpaid reservations require no refund. Cancellation is not available on or after the scheduled arrival date. If you already paid at the hotel, the hotel handles your refund directly. This demo application does not transfer money.
  - Arabic: الإلغاء: يُرجى التواصل مع الفندق هاتفيًا قبل تاريخ الوصول المحدد. يتولى الموظفون المخوّلون إلغاء الحجز مجانًا وإتاحة الغرفة من جديد. تحصل الحجوزات المدفوعة إلكترونيًا بشكل تجريبي على استرداد تجريبي كامل، ولا يلزم أي استرداد للحجوزات غير المدفوعة. لا يمكن إلغاء الحجز في يوم الوصول المحدد أو بعده. إذا كنت قد دفعت في الفندق، يتولى الفندق ردّ المبلغ إليك مباشرةً. هذا التطبيق التجريبي لا يحوّل أي أموال.
- Special requests are optional and not guaranteed. Only accommodation is booked; other hotel services are informational.
- Contact: the supplied contact information is shown in Help & Contact.

Privacy Policy:
- Account/contact details and booking details are collected solely to operate the demo reservation and account-management functions; passwords are stored in hashed form, not plaintext.
- No real card number/CVV, passport/ID or live location is requested.
- Your booking details are visible to you and to authorized hotel staff who need them to manage your reservation. Your confirmation PDF can be opened only from your own account. For privacy inquiries, contact the hotel.
  - Arabic: تظهر تفاصيل حجزك لك ولموظفي الفندق المخوّلين الذين يحتاجون إليها لإدارة الحجز. ولا يمكن فتح ملف تأكيد الحجز (PDF) إلا من حسابك. للاستفسارات المتعلقة بالخصوصية، يُرجى التواصل مع الفندق.
- Session/language cookies support authentication and preference. Do not invent retention periods or third-party practices; document actual hosting and data handling before public deployment.
