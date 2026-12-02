# Winter Ready — Acuity setup (about 20 minutes)

The winter page (winter.html) shows the Acuity booking calendar once the link
is pasted in. Until then it shows a "Text Kyle to hold a spot" button.
Menu names below can differ slightly in Acuity's current layout.

## 1. Account
- Sign up at acuityscheduling.com (it's run by Squarespace). Use an email Kyle can also get into.
- A paid plan is needed to take payments. If a feature below is locked, move up to the **Emerging** plan.
- Settings → Business settings → set time zone to **Eastern**.

## 2. Make the Winter class
Appointments → Appointment Types → **New Type**

| Setting | Value |
|---|---|
| Name | Winter Ready Pitching Program |
| Duration | 60 min (or however long a session runs) |
| Price | **$497.99** (winter special, reg. $600) |
| Class / group | Check **"This is a class"** (group) |
| Max people per class | **4** |
| Location | Fort Lauderdale. Kyle texts the field details after booking |

Description:
> Pick your group. This books your pitcher into that group for all 5 weeks,
> Dec 7 – Jan 8, plus Saturdays and every day over winter break. $497.99 total (winter special, reg. $600).

## 3. Add the 4 group times
Booking a class = joining that group for all 5 weeks, so only add the **first day of each group**.
Availability → **Offer classes** (or Class times) → pick Winter Ready → add:

| Group | Date and time | Spots |
|---|---|---|
| Daytime 9 AM | Mon Dec 7, 9:00 AM | 4 |
| Daytime 11 AM | Mon Dec 7, 11:00 AM | 4 |
| After school | Mon Dec 7, 3:45 PM | 4 |
| Saturday only | Sat Dec 12, 9:00 AM | 4 |

When a class fills, Acuity stops showing it. To open another group, add another class at that time.
Turn on **Show number of spots left** (Customize Appearance / Scheduling Page options).

## 4. Questions to ask (Intake form)
Customize → Intake Form Questions → **New form**, attach it to Winter Ready only.
Acuity already asks for name, phone and email. Whoever books (player or parent) uses their own details there.
1. Player's name (required)
2. Player's age (required)
3. Any arm pain or injuries in the last year? If yes, what happened, and is he cleared to throw? (required)
4. Team / level (optional, e.g. 14U travel, JV, varsity)

## 5. Payment
Integrations → **Stripe** (Square and PayPal also work) → connect **Kyle's/PITCH3's** account, not a personal one.
Then in payment settings, make payment **required at booking**.

## 6. Notifications
- Emails & Texts → set the client confirmation:
  "You're booked and paid. Kyle will text you the field location and schedule within 24 hours."
- Make sure Kyle gets an email/text for every new booking (Notifications → "Email me when…").

## 7. Test it
- Make a **100% off coupon** (Business settings → Coupons), book one spot as a fake parent, check the
  confirmation email, then cancel that booking and **delete the coupon**.

## 8. Meta Pixel
Integrations → **Facebook Pixel** → paste the Pixel ID (same one that goes in `assets/pixel.js`).
This is what tells Meta when someone actually books.

## 9. Put it on the site
Scheduling Page → **Direct link** → choose the Winter Ready class only. Copy that link
(looks like `https://app.acuityscheduling.com/schedule.php?owner=…&appointmentType=…`
or `https://yourname.as.me/…`) and paste it into winter.html:

```js
var BOOKING_URL = "PASTE_ACUITY_LINK_HERE";
```

**Late joiners** (after Dec 7): they text Kyle. He adds them to the group in Acuity himself
and sends a payment link for $99 x weeks left.

## Still to decide
- Confirm the field is free weekdays at 3:45 PM
- Meta Pixel ID → `assets/pixel.js` and Acuity
- Updates: Kyle texts each family or player directly (no group chat; some players book for themselves)

## Two funnels (video ad vs picture ad)
Both ads go to the same page, and the link decides what shows at the top:

| Ad | Website URL to put in the Meta ad | Top of page |
|---|---|---|
| Video reel (story) | `https://pitch3performance.com/winter.html?ad=video` | The reel, with a "Tap for sound" button |
| Picture flyer (story) | `https://pitch3performance.com/winter.html?ad=photo` | The flyer image |

Everything below (schedule, price, booking calendar, FAQ) is the same in both.

How to tell which one works:
- **Meta Ads Manager**: run both ads in the same ad set and compare cost per booking (Purchase).
  Each booking event also carries `content_category` = `winter-video` or `winter-photo`.
- Acuity reports each finished booking to Meta (step 8 below), and Meta credits it to whichever ad they clicked.
