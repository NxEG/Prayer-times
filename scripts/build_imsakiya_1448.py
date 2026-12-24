#!/usr/bin/env python3
"""Build the Ramadan 1448 imsakiyya: twelve city pages plus a print PDF and a
phone PDF for each city.

Run:  python3 scripts/build_imsakiya_1448.py [slug ...]

The times come from the same _times() engine that renders every city page on
the site, so the pages and the PDFs cannot drift from the site's own times.
Isha follows the Umm al-Qura rule: maghrib + 120 minutes inside Ramadan.
"""
import json
import os
import re
import subprocess
import sys
import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --- the site's own engine, executed up to the point where the nightly refresh
# --- starts doing network work ------------------------------------------------
_src = open(os.path.join(ROOT, "scripts", "update_times.py"), encoding="utf-8").read()
_cut = _src.index("PRE = {")
_ns = {"__file__": os.path.join(ROOT, "scripts", "update_times.py"), "__name__": "imsakmod"}
exec(compile(_src[:_cut], "update_times.py", "exec"), _ns)
META = _ns["META"]
_times = _ns["_times"]
f12 = _ns["f12"]
_hm = _ns["_hm"]

SITE = "https://prayertimessaudi.com"
YEAR_H = 1448
START = datetime.date(2027, 2, 8)   # 1 Ramadan 1448 by Umm al-Qura
DAYS = 29

CITIES = ["riyadh", "jeddah", "mecca", "al-madina", "dammam", "khobar",
          "tabuk", "abha", "buraydah", "khamis-mushayt", "hail", "najran",
          "kharj", "bish", "muhayil", "bisha", "unaizah", "hafar-al-batin", "jubail",
          "dumat-al-jandal", "rafaah", "sharurah"]

MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
          "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar(n):
    # Western numerals, matching every other page and PDF on the site
    return str(n)


def long_date(d):
    return f"{ar(d.day)} {MONTHS[d.month - 1]} {ar(d.year)}"


def short_date(d):
    return f"{ar(d.day)} {MONTHS[d.month - 1]}"


_ROWS = {}


def build_rows(slug):
    """29 rows of times for one city, formatted the way the site formats them.

    Cached: the all-cities table asks for all 73 cities and the per-city facts ask
    for Riyadh again on every page, and recomputing the same 29 days is wasted work.
    """
    if slug in _ROWS:
        return _ROWS[slug]
    c = META[slug]
    rows = []
    for i in range(DAYS):
        d = START + datetime.timedelta(days=i)
        t = _times(d.year, d.month, d.day, c["lat"], c["lon"], 3)
        fajr = _hm(t["fajr"])
        maghrib = _hm(t["maghrib"])
        rows.append({
            "n": i + 1,
            "date": d,
            "fajr": f12(fajr),
            "sunrise": f12(_hm(t["sunrise"])),
            "dhuhr": f12(_hm(t["dhuhr"])),
            "asr": f12(_hm(t["asr"])),
            "maghrib": f12(maghrib),
            "isha": f12(_hm(t["maghrib"], 120)),
            "_f": h24(fajr), "_m": h24(maghrib),
        })
    _ROWS[slug] = rows
    return rows


def h24(txt):
    return int(txt[:2]) * 60 + int(txt[3:5])


def mins(txt):
    m = re.match(r"(\d{1,2}):(\d{2})\s*([صم])", txt.strip())
    h, mi, ap = int(m.group(1)), int(m.group(2)), m.group(3)
    if ap == "م" and h != 12:
        h += 12
    if ap == "ص" and h == 12:
        h = 0
    return h * 60 + mi


def hm(x):
    """minutes -> '12 س 31 د' style duration."""
    h, m = divmod(int(round(x)), 60)
    if m == 0:
        return f"{ar(h)} ساعة"
    return f"{ar(h)} ساعة و{ar(m)} دقيقة"


# ---------------------------------------------------------------------------
# Per-city prose. Every city gets its own paragraphs and its own angle; the
# numbers in them are filled from the computed table, never typed by hand.
# ---------------------------------------------------------------------------
PROSE = {
"riyadh": {
 "intro": "الرياض هي المدينة اللي بنقيس عليها في كل الصفحات، لأنها المدينة اللي أكثر الناس بتدوّر على مواقيتها في السعودية. أول يوم في رمضان ١٤٤٨ يبدأ الصيام فيه الساعة {fajr1} وينتهي بالإفطار الساعة {iftar1}، يعني حوالي {fast1} صيام. آخر يوم في الشهر يوصل الإفطار لـ{iftar29}، والصيام يطول لـ{fast29}.",
 "local": "الفرق بين أول يوم وآخر يوم في الرياض حوالي {spread} دقيقة في الإفطار، وده اللي بيخلي كتير من الناس تتفاجئ إن التوقيت بيتحرك كل أسبوع. لو بتحسب إفطارك من إمساكية مطبوعة قديمة، الفرق ده هو اللي بيخليك تفطر متأخر.",
 "close": "الرياض في وسط الجزيرة، وده اللي بيخلي أوقاتها بين الشرقية اللي بتفطر قبلها بحوالي {vs_dammam} دقيقة، والغربية اللي بتفطر بعدها بتلت ساعة تقريبًا.",
},
"jeddah": {
 "intro": "جدة على البحر الأحمر، وده اللي بيميز إمساكيتها: الشمس بتغيب فيها بعد الرياض بحوالي {delta} دقيقة في أول يوم، فالإفطار بييجي الساعة {iftar1} والصيام بياخد {fast1}. آخر الشهر الإفطار بيبقى {iftar29} والصيام {fast29}.",
 "local": "أطول نهار صيام في جدة مش في آخر الشهر زي ما ناس كتير بتفتكر، لكن الفرق بين أول يوم وآخره حوالي {spread} دقيقة بس، وهو فرق صغير لو قارنته بمدن تانية في القائمة. الرطوبة على الساحل بتخلي الإحساس بالعطش أشد من الرقم نفسه، وده سبب إن سكان جدة بيفضلوا الإفطار على مياه وتمر قبل أي حاجة تانية.",
 "close": "مكة المكرمة قريبة من جدة في التوقيت، والفارق بينهم دقيقتين في أول يوم، فمين ما يقدرش يستخدم إمساكية جدة لو هو في مكة أو العكس لازم ياخد باله من الفرق الصغير ده.",
},
"mecca": {
 "intro": "إمساكية مكة المكرمة هي أكتر إمساكية بتتدور عليها في رمضان، لأن الحرم بيمتلئ بالمعتمرين والصايمين من كل مكان. أول يوم: الإمساك {fajr1}، والإفطار {iftar1}، ومدة الصيام {fast1}.",
 "local": "الإفطار في مكة بيتأخر عن الرياض بحوالي {delta} دقيقة، وده فرق الناس اللي جاية من الرياض بتحس بيه في أول يومين. في آخر الشهر الإفطار يوصل {iftar29}، يعني الشهر كله بيتحرك حوالي {spread} دقيقة بس.",
 "close": "الصلاة في الحرم بتاخد وقت أطول من المسجد العادي، فالناس بتفطر على تمر ومياه الأول وبعدين تصلي المغرب، وبعدها تكمّل أكلها. الإمساكية هنا بتحسب الفجر بتوقيت أم القرى، والالتزام بالإمساك بيبدأ قبل الفجر بشوية احتياطًا.",
},
"al-madina": {
 "intro": "المدينة المنورة بتفطر بعد الرياض بحوالي {delta} دقيقة في أول يوم، والإمساك فيها {fajr1}. الصيام في أول يوم {fast1}، وبيطول لـ{fast29} في آخر الشهر.",
 "local": "الصيام في المدينة بيطول من {fast1} في أول يوم لـ{fast29} في آخر يوم، والفرق في الإفطار بين أول الشهر وآخره حوالي {spread} دقيقة. المسجد النبوي بيمتلئ قبل المغرب بساعة، فالوقت العملي للإفطار في البيت أو الفندق بيكون بعد الأذان بشوية.",
 "close": "لو جاي من جدة أو مكة، توقيت المدينة متأخر عنهم في العادة، فمتستخدمش إمساكية مدينة تانية وانت في المدينة.",
},
"dammam": {
 "intro": "الدمام فيها أبكر إفطار في القائمة كلها: {iftar1} في أول يوم، يعني قبل الرياض بحوالي {vs_riyadh} دقيقة. الصيام في أول يوم {fast1}، وآخر يوم {iftar29} بمدة {fast29}.",
 "local": "الشرقية بتقع على الخليج في الشرق، والشمس بتغيب فيها قبل وسط الجزيرة، وده اللي بيفسّر الفرق. الفرق بين أول يوم وآخر يوم في الإفطار حوالي {spread} دقيقة، وهو أكبر شوية من المدن اللي في الغرب.",
 "close": "الخبر والظهران والقطيف قريبين جدًا من الدمام في التوقيت، والفارق بينهم دقيقة أو أقل، فإمساكية الدمام بتنفع للي فيهم مع مراجعة الفرق.",
},
"khobar": {
 "intro": "الخبر بتفطر في نفس دقيقة الدمام تقريبًا: {iftar1} في أول يوم، و{iftar29} في آخر يوم، والصيام بيبدأ بـ{fast1} ويوصل {fast29}. اللي بيفرق بينهم دقيقة واحدة في بعض الأيام، مش أكتر.",
 "local": "الإمساك في الخبر {fajr1}، والشروق بعد الفجر بحوالي {suhoor} دقيقة، وده وقت السحور العملي: لو خلّصت سحورك قبل الشروق بالوقت ده تكون لسه في الأمان.",
 "close": "كثير من الناس في الخبر بيدوّروا على إمساكية الدمام، والنتيجة واحدة تقريبًا. الفرق الوحيد إن بعض التقاويم بتحسب العصر بمعامل ظل مختلف بدقيقة، فلو لقيت اختلاف دقيقة في العصر ده مش خطأ.",
},
"tabuk": {
 "intro": "تبوك في أقصى الشمال الغربي، وده اللي بيخليها أحدث مدينة في الإفطار في القائمة: {iftar1} في أول يوم، أي بعد الرياض بحوالي {delta} دقيقة. الصيام فيها {fast1}، وبيوصل {fast29} في آخر يوم.",
 "local": "بعد تبوك عن الرياض في خط الطول هو السبب، مش المسافة. في آخر الشهر الإفطار بيبقى {iftar29}، والفرق بين أول يوم وآخر يوم حوالي {spread} دقيقة. لو انت في حالة تبوك أو الوجه أو ضبا، التوقيت هيكون قريب من ده.",
 "close": "الشمال الغربي بيسجل أطول نهار في الصيف وأقصر نهار في الشتاء، فالإمساكية في رمضان بتتأثر بالموقع أكتر من أي حاجة تانية.",
},
"abha": {
 "intro": "أبها في مرتفعات عسير، وبتحسب بتوقيت أم القرى زي باقي المدن. أول يوم: إمساك {fajr1}، إفطار {iftar1}، وصيام {fast1}، وهو أطول صيام في القائمة كلها في أول يوم.",
 "local": "الارتفاع مش بيغيّر حساب الوقت، لكنه بيغيّر إحساسك بيه: الهوا في أبها أبرد من الساحل، والصايم بيعطش أقل، وده بيفرق في آخر النهار. الإفطار في آخر الشهر {iftar29}، ومدة الصيام {fast29}.",
 "close": "الفرق بين أبها والرياض في الإفطار حوالي {delta} دقيقة، وأبها بتفطر بعد الرياض لأنها في الجنوب الغربي.",
},
"buraydah": {
 "intro": "بريدة في وسط الجزيرة شمال الرياض، وإمساكيتها قريبة من الرياض بفرق {delta} دقيقة في الإفطار. أول يوم إفطار {iftar1} وإمساك {fajr1}، وآخر يوم إفطار {iftar29}.",
 "local": "منطقة القصيم جوها جاف في رمضان، والفرق الحراري بين النهار والليل كبير، وده بيخلي وقت السحور مهم أكتر من أي وقت تاني في السنة. الصيام بيطول من {fast1} لـ{fast29}.",
 "close": "عنيزة والرس والزلفي قريبين من بريدة في التوقيت، فإمساكية بريدة بتنفع لهم مع فرق دقائق بسيط.",
},
"khamis-mushayt": {
 "intro": "خميس مشيط في عسير، وتوقيتها قريب جدًا من أبها: الإفطار {iftar1} في أول يوم، و{iftar29} في آخر يوم. الإمساك {fajr1} والصيام {fast1} في البداية.",
 "local": "الفرق بين خميس مشيط وأبها في الإفطار حوالي دقيقة واحدة، لكن الفرق بينها وبين الرياض حوالي {delta} دقيقة. الصيام هنا من أطول الصيام في القائمة، وبيوصل {fast29} في آخر الشهر.",
 "close": "لو بتتنقل بين خميس مشيط وأبها كل يوم، الفرق بينهم مش هيفرق معاك، لكن الفرق مع المدن اللي في الشمال بيفرق فعلًا.",
},
"hail": {
 "intro": "حائل في شمال وسط الجزيرة، وإفطارها في أول يوم {iftar1}، أي بعد الرياض بحوالي {delta} دقيقة. الإمساك {fajr1}، ومدة الصيام {fast1}، وآخر الشهر الإفطار {iftar29}.",
 "local": "الفرق بين أول يوم وآخر يوم في حائل حوالي {spread} دقيقة، وهو من أكبر الفروق في القائمة، فلو مطبعتش الإمساكية كل أسبوع هتلاقي نفسك بتفطر على وقت قديم.",
 "close": "حايل باردة في الشتاء، ورمضان ١٤٤٨ واقع في فبراير ومارس، فالجو بيكون لطيف والصيام أسهل من رمضان اللي بييجي في الصيف.",
},
"najran": {
 "intro": "نجران في أقصى الجنوب، وإفطارها {iftar1} في أول يوم، أي بعد الرياض بحوالي {delta} دقيقة. الإمساك {fajr1}، والصيام {fast1}، وبيوصل {fast29} في آخر الشهر.",
 "local": "الجنوب بيسجل أطول نهار صيام في القائمة، ومع إن الفرق بالدقايق مش كبير، الإحساس بيه مختلف لأن الشمس بتكون عمودية أكتر. الإفطار في آخر الشهر {iftar29}، والفرق بين أول وآخر يوم حوالي {spread} دقيقة.",
 "close": "شرورة والخوبة قريبين من نجران في التوقيت، ولو انت فيهم استخدم إمساكية نجران وراجع فرق الدقايق.",
},
"kharj": {
 "intro": "الخرج جنوب الرياض، وقريبة منها لدرجة إن إفطار أول يوم رمضان فيها {iftar1}، يعني فرق {delta} دقيقة بس عن الرياض. الإمساك {fajr1}، ومدة الصيام {fast1}، وفي آخر يوم الشهر الإفطار {iftar29}.",
 "local": "الخرج واحة زراعية، وناس كتير فيها بتتنقل للرياض كل يوم، فبعضهم بيعتمد على إمساكية الرياض. الفرق بينهم {delta} دقيقة، وده مش هيفرق في الإفطار، لكن الفرق بين أول الشهر وآخره {spread} دقيقة، وده اللي بيفرق لو الجدول اللي معاك قديم.",
 "close": "لو انت في السيح أو الدلم، التوقيت هو هو تقريبًا، ومفيش داعي تغيّر الجدول. الخرج بتفطر في آخر يوم {iftar29}، والصيام بيوصل {fast29}.",
},
"bish": {
 "intro": "بيش في سهل تهامة بمنطقة جازان، وده اللي بيخلي إفطارها من أبكر الإفطارات في القائمة: {iftar1} في أول يوم، أي فرق {delta} دقيقة عن الرياض. الإمساك {fajr1}، والصيام {fast1}، وآخر الشهر الإفطار {iftar29}.",
 "local": "الرطوبة في تهامة بتخلي الإحساس بالصيام أصعب من الرقم نفسه، مع إن مدة الصيام في أول يوم {fast1}. الفرق بين أول الشهر وآخره في الإفطار {spread} دقيقة بس، فالإمساكية هنا ثابتة نسبيًا ومش محتاجة تطبعها كل أسبوع.",
 "close": "صبيا وأبو عريش وصامطة قريبين من بيش في التوقيت، والفارق بينهم دقايق قليلة، فإمساكية بيش بتنفع للي فيهم مع مراجعة الفرق. الجدول محسوب على إحداثيات بيش نفسها مش على جازان المدينة.",
},
"muhayil": {
 "intro": "محايل عسير بتقع غرب أبها، وإفطار أول يوم فيها {iftar1}، بفرق {delta} دقيقة عن الرياض. الإمساك {fajr1}، والصيام {fast1}، وفي آخر يوم الشهر الإفطار {iftar29}.",
 "local": "محايل أقرب لتهامة من أبها، فالجو فيها أدفأ والرطوبة أعلى شوية. تحرك الإفطار خلال الشهر {spread} دقيقة، وده اللي بيخلي الاعتماد على جدول مطبوع من أول الشهر مش دقيق في آخره.",
 "close": "رجال ألمع والمجاردة قريبين في التوقيت، والفرق بين محايل وأبها دقايق قليلة، فلو انت بينهم استخدم الأقرب ليك وراجع فرق الدقايق.",
},
"bisha": {
 "intro": "بيشة في شمال عسير، على وادي بيشة المعروف بالنخيل. إفطار أول يوم {iftar1}، والإمساك {fajr1}، والصيام {fast1}، وآخر يوم الشهر الإفطار {iftar29}.",
 "local": "بيشة بعيدة عن الساحل وعن المرتفعات العالية، فجوها جاف والحرارة نهارًا عالية. الفرق بين أول يوم وآخر يوم في الإفطار {spread} دقيقة، والجدول ده محسوب على إحداثيات بيشة نفسها مش على أبها.",
 "close": "تثليث ووادي الدواسر في نفس النطاق تقريبًا، ولو انت فيهم راجع فرق الدقايق قبل ما تعتمد جدول بيشة.",
},
"unaizah": {
 "intro": "عنيزة في القصيم، وقريبة من بريدة لدرجة إن الفرق بينهم دقايق قليلة. إفطار أول يوم {iftar1} بفرق {delta} دقيقة عن الرياض، والإمساك {fajr1}، والصيام {fast1}.",
 "local": "القصيم جوها جاف والفرق بين حرارة النهار والليل كبير، فالسحور فيها مهم أكتر من أي وجبة تانية. تحرك الإفطار خلال الشهر {spread} دقيقة، ومدة الصيام بتوصل {fast29} في آخر يوم.",
 "close": "بريدة والبكيرية والرس قريبين في التوقيت، فأي إمساكية ليهم بتنفع لعنيزة بفرق دقائق. لو بتفطر في عنيزة وتصلي في بريدة، متغيّرش التوقيت.",
},
"hafar-al-batin": {
 "intro": "حفر الباطن في شمال المنطقة الشرقية، على طريق الكويت. إفطار أول يوم {iftar1}، والإمساك {fajr1}، والصيام {fast1}، وآخر يوم الشهر الإفطار {iftar29}.",
 "local": "حفر الباطن أبعد عن الخليج من الدمام، فإفطارها بيتأخر عنها شوية. الفرق بين أول يوم وآخر يوم {spread} دقيقة، والمدة بتوصل {fast29} في آخر الشهر.",
 "close": "القيصومة والخبراء والقرية العليا قريبين في التوقيت، فإمساكية حفر الباطن بتنفع ليهم مع مراجعة الدقايق.",
},
"jubail": {
 "intro": "الجبيل على الخليج في المنطقة الشرقية، وإفطارها من أبكر الإفطارات في القائمة: {iftar1} في أول يوم، أي فرق {delta} دقيقة عن الرياض. الإمساك {fajr1}، والصيام {fast1}.",
 "local": "الجبيل شمال الدمام، فإفطارها بيتأخر عنها دقايق قليلة. الفرق بين أول يوم وآخر يوم في الإفطار {spread} دقيقة، والصيام في آخر يوم {fast29}.",
 "close": "الجبيل الصناعية والجبيل البلد في نفس التوقيت تقريبًا، والفرق بين الجبيل والدمام دقايق قليلة، فلو انت بينهم استخدم الأقرب وراجع الفرق.",
},


"dumat-al-jandal": {
 "intro": "دومة الجندل في منطقة الجوف شمال غرب المملكة، وإفطار أول يوم رمضان فيها {iftar1}، أي بعد الرياض بحوالي {delta} دقيقة. الإمساك {fajr1}، والصيام {fast1}، وآخر يوم الشهر الإفطار {iftar29}.",
 "local": "دومة الجندل قريبة من سكاكا، والفرق بينهم دقايق قليلة، فالناس في الجوف بيعتمدوا على نفس الجدول تقريبًا. الفرق بين أول الشهر وآخره في الإفطار {spread} دقيقة، وده اللي بيخلي الجدول المطبوع من أول الشهر مش دقيق في آخره.",
 "close": "سكاكا والقريات قريبين في التوقيت، والفرق بين دومة الجندل والرياض في أول يوم {delta} دقيقة. الجدول محسوب على إحداثيات دومة الجندل نفسها مش على الجوف كمنطقة.",
},
"rafaah": {
 "intro": "رفحاء في منطقة الحدود الشمالية على طريق العراق، وإفطار أول يوم فيها {iftar1} بفرق {delta} دقيقة عن الرياض. الإمساك {fajr1}، والصيام {fast1}، وآخر يوم الشهر الإفطار {iftar29}.",
 "local": "رفحاء من المدن الشمالية اللي بيتأخر فيها الإفطار، والفرق بين أول يوم وآخر يوم {spread} دقيقة. الجو فيها جاف وبارد في فبراير، والسحور فيها مهم لأن النهار بيطول لـ{fast29} في آخر الشهر.",
 "close": "عرعر وطريف قريبين في التوقيت، والفارق بينهم دقايق قليلة، فإمساكية رفحاء بتنفع للي فيهم مع مراجعة الفرق.",
},
"sharurah": {
 "intro": "شرورة في أقصى جنوب منطقة نجران على حدود الربع الخالي، وإفطار أول يوم فيها {iftar1}، بفرق {delta} دقيقة عن الرياض. الإمساك {fajr1}، والصيام {fast1}، وآخر يوم الشهر الإفطار {iftar29}.",
 "local": "شرورة أبعد مدينة في الجنوب الشرقي في القائمة، والفرق بين أول يوم وآخر يوم في الإفطار {spread} دقيقة. الحرارة فيها عالية حتى في فبراير، فالسحور والترطيب بيفرقوا أكتر من المدن الشمالية.",
 "close": "نجران قريبة من شرورة في التوقيت بفرق دقايق، والخوبة كذلك، فإمساكية شرورة بتنفع للي فيهم مع مراجعة الفرق.",
},
}


DOWNLOAD_BLURB = {
 "riyadh": "نسخة الرياض جاهزة للطباعة على ورقة A4 واحدة، والنسخة التانية معمولة للموبايل بعمودين كبيرين تقراها من غير زوم.",
 "jeddah": "ملف جدة بيتطبع على A4 في ورقة واحدة، وفي نسخة موبايل مختصرة فيها الإمساك والإفطار بس لو مش عايز الجدول كله.",
 "mecca": "اطبع إمساكية مكة على A4 وعلّقها، أو نزّل نسخة الموبايل اللي فيها عمودين كبار وتفتحها بسرعة وانت في الحرم.",
 "al-madina": "نسخة المدينة للطباعة على A4، ومعاها نسخة تانية مخصوصة للموبايل بحجم خط كبير يبان على الشاشة في الشمس.",
 "dammam": "الملف بيتطبع على ورقة A4 واحدة، ونسخة الموبايل بتاعت الدمام فيها الإمساك والإفطار بعمودين كبار.",
 "khobar": "نزّل نسخة الخبر للطباعة على A4، أو نسخة الموبايل اللي بتقراها بضغطة واحدة كل يوم.",
 "tabuk": "نسخة تبوك جاهزة للطباعة على A4، ونسخة تانية للموبايل مقسومة على صفحتين بخط كبير.",
 "abha": "اطبع إمساكية أبها على A4 أو خد نسخة الموبايل، الاتنين فيهم نفس الأرقام بس الموبايل أسهل في القراءة.",
 "buraydah": "ملف بريدة بيتطبع على A4، والنسخة التانية معمولة للموبايل وبتفتح على طول من غير ما تكبر الشاشة.",
 "khamis-mushayt": "نسخة خميس مشيط للطباعة على A4، ونسخة موبايل بعمودين بس: الإمساك والإفطار.",
 "hail": "نزّل نسخة حائل للطباعة على ورقة A4 واحدة، أو النسخة اللي على قد شاشة الموبايل.",
 "najran": "نسخة نجران للطباعة على A4، ومعاها نسخة موبايل بخط كبير تنفع لو نظرك مش مساعدك على الشاشة الصغيرة.",
 "kharj": "نسخة الخرج جاهزة للطباعة على ورقة A4 واحدة، ومعاها نسخة موبايل بعمودين كبار للإمساك والإفطار.",
 "bish": "اطبع إمساكية بيش على A4 وعلّقها، أو نزّل نسخة الموبايل اللي فيها الإمساك والإفطار بس بخط كبير.",
 "muhayil": "ملف محايل بيتطبع على ورقة A4 واحدة، ونسخة الموبايل بتفتح على طول بخط كبير من غير زوم.",
 "bisha": "نسخة بيشة للطباعة على A4، ونسخة تانية للموبايل مقسومة على صفحتين بعمودين.",
 "unaizah": "نزّل نسخة عنيزة للطباعة على A4، أو نسخة الموبايل اللي بتقراها كل يوم بضغطة.",
 "hafar-al-batin": "نسخة حفر الباطن جاهزة للطباعة على A4، ومعاها نسخة موبايل مختصرة.",
 "jubail": "اطبع إمساكية الجبيل على A4 أو خد نسخة الموبايل، الاتنين فيهم نفس الأرقام.",

"dumat-al-jandal": "نسخة دومة الجندل جاهزة للطباعة على ورقة A4 واحدة، ومعاها نسخة موبايل بعمودين كبار.",
"rafaah": "اطبع إمساكية رفحاء على A4 وعلّقها، أو نزّل نسخة الموبايل اللي فيها الإمساك والإفطار بس.",
"sharurah": "ملف شرورة بيتطبع على A4 في ورقة واحدة، ونسخة الموبايل بتفتح على طول بخط كبير.",
}

NOTES = {
 "riyadh": "أوقات الرياض في الإمساكية دي بتتغير كل أسبوع تقريبًا، فلو علّقت نسخة مطبوعة على الحيطة راجعها كل خميس قبل ما تعتمد عليها.",
 "jeddah": "الإفطار في جدة بيتأخر عن الرياض بنص ساعة تقريبًا، فلو صايم عند أهللك في الرياض وانت في جدة متعتمدش على توقيتهم.",
 "mecca": "في الحرم الأذان بيتأخر شوية عن الوقت المحسوب في بعض الأيام، والأفضل تفطر على وقت الإمساكية وبعدين تصلي.",
 "al-madina": "لو انت في المدينة وصلّيت في الحرم، خد معاك تمر ومياه قبل المغرب، لأن الخروج بعد الأذان بياخد وقت.",
 "dammam": "الدمام بتفطر قبل الرياض بربع ساعة تقريبًا، فالناس اللي بتتنقل بينهم كل أسبوع لازم تغيّر الإمساكية معاها.",
 "khobar": "الخبر والدمام في نفس الدقيقة تقريبًا، فلو نسيت إمساكية الخبر استخدم الدمام وانت مطمّن.",
 "tabuk": "تبوك بتفطر بعد الرياض بنص ساعة تقريبًا، وده أكبر فرق في القائمة، فمتستخدمش إمساكية الرياض لو انت في تبوك.",
 "abha": "أبها من أطول المدن صيامًا في القائمة، والسحور فيها مهم أكتر من أي مدينة تانية، فمتأخرش السحور لآخر دقيقة.",
 "buraydah": "بريدة قريبة من الرياض في التوقيت بفرق تسع دقايق بس، فأي إمساكية للرياض بتنفع تقريبًا.",
 "khamis-mushayt": "خميس مشيط وأبها في نفس الدقيقة تقريبًا، فأي إمساكية للاتنين تنفع للتنين مع فرق دقيقة واحدة.",
 "hail": "حائل من أكبر المدن في تحرك الإفطار خلال الشهر، فلو مطبعتش النسخة الجديدة هتفطر على وقت قديم.",
 "najran": "نجران في الجنوب، وإفطارها بعد الرياض بعشرين دقيقة تقريبًا، والفرق بيتحرك شوية كل أسبوع.",
"kharj": "الخرج قريبة من الرياض في التوقيت، لكن لو انت مسافر بينهم كل يوم خد بالك إن الفرق بيتحرك شوية خلال الشهر.",
"bish": "بيش من أبكر المدن إفطارًا في القائمة، فلو صايم عند أهللك في الرياض وانت في بيش متعتمدش على توقيتهم.",
"muhayil": "محايل أقرب لتهامة من أبها، فجوها أدفأ، ومتأخرش السحور لآخر دقيقة.",
"bisha": "بيشة جافة والحرارة فيها عالية نهارًا، فالسحور مهم، والفرق بين أول الشهر وآخره مش كبير لكنه موجود.",
"unaizah": "عنيزة وبريدة في نفس الدقيقة تقريبًا، فأي إمساكية للاتنين تنفع للتنين.",
"hafar-al-batin": "حفر الباطن أبعد عن الخليج من الدمام، فإفطارها بيتأخر عنها شوية، وده بيفرق لو بتتنقل بينهم.",
"jubail": "الجبيل والدمام قريبين، والفارق بينهم دقايق قليلة، فمتقلقش لو استخدمت إمساكية الدمام يوم.",


"dumat-al-jandal": "دومة الجندل وسكاكا في نفس الدقيقة تقريبًا، فأي إمساكية للاتنين تنفع للتنين.",
"rafaah": "رفحاء من المدن الشمالية، وإفطارها بيتأخر عن الرياض، فمتستخدمش إمساكية الرياض لو انت في رفحاء.",
"sharurah": "شرورة بعيدة عن نجران المدينة بحوالي ساعة، لكن التوقيت قريب، فراجع الفرق قبل ما تعتمد.",
}

SHARED_NOTE = "الأوقات محسوبة بطريقة أم القرى، ويُحسب العصر على ظل المثل وقد يفرق دقيقة عن بعض التقاويم، وبداية الشهر ونهايته تتبعان إعلان الجهات الشرعية برؤية الهلال."

HOWTO = [
 "طريقة الاستخدام: افتح الملف على الموبايل أو اطبعه، وحدد اليوم اللي انت فيه، وخد وقت الإمساك والإفطار بس لو مستعجل. الأوقات كلها بتوقيت السعودية وبتقويم أم القرى.",
 "إزاي تقرا الجدول: عمود الإمساك هو نفس وقت الفجر، وبعده الشروق والظهر والعصر، وعمود الإفطار هو المغرب، وبعده العشاء. الأيام العشرة الأخيرة محددة بلون مختلف لأنها العشر الأواخر.",
 "قبل ما تعتمد الجدول: بداية رمضان ونهايته بتتبع إعلان الجهات الشرعية برؤية الهلال، فممكن اليوم الأول يتقدم أو يتأخر يوم عن الحساب. الأرقام هنا حساب أم القرى، والمرجع عند الاختلاف هو أذان بلدك.",
]

ASR_NOTE = "يُحسب العصر على ظل المثل، وقد يفرق دقيقة عن بعض التقاويم."


def facts(slug):
    c = META[slug]
    rows = build_rows(slug)
    r0, r29 = rows[0], rows[-1]
    fast1 = r0["_m"] - r0["_f"]
    fast29 = r29["_m"] - r29["_f"]
    riyadh = build_rows("riyadh")
    # day length is sunrise -> maghrib, not fajr -> maghrib: the fasting day and the
    # daylight are different numbers and a page that mixes them is wrong by an hour
    day1 = mins(r0["maghrib"]) - mins(r0["sunrise"])
    day29 = mins(r29["maghrib"]) - mins(r29["sunrise"])
    # the reference city cannot be compared with itself; it is measured against Dammam
    vs_label = ("الفرق عن الدمام في أول يوم" if slug == "riyadh"
                else "الفرق عن الرياض في أول يوم")
    vs_val = (mins(riyadh[0]["maghrib"]) - mins(build_rows("dammam")[0]["maghrib"]) if slug == "riyadh"
              else mins(r0["maghrib"]) - mins(riyadh[0]["maghrib"]))
    return {
        "name": c["name"], "region": c.get("region", ""),
        "fajr1": r0["fajr"], "iftar1": r0["maghrib"],
        "iftar29": r29["maghrib"], "isha29": r29["isha"],
        "fast1": hm(fast1), "fast29": hm(fast29),
        "spread": ar(mins(r29["maghrib"]) - mins(r0["maghrib"])),
        "delta": ar(abs(mins(r0["maghrib"]) - mins(riyadh[0]["maghrib"]))),
        "vs_riyadh": ar(mins(riyadh[0]["maghrib"]) - mins(r0["maghrib"])),
        "vs_dammam": ar(mins(r0["maghrib"]) - mins(build_rows("dammam")[0]["maghrib"])),
        "suhoor": ar(mins(r0["sunrise"]) - mins(r0["fajr"])),
        "day1": hm(day1), "day29": hm(day29), "daygrow": ar(day29 - day1),
        "vs_label": vs_label, "vs_val": ar(abs(vs_val)),
        "rows": rows,
    }


def fill(text, f):
    return text.format(**{k: v for k, v in f.items() if isinstance(v, (str, int))})


# ---------------------------------------------------------------------------
# PDF: a print sheet built from the same rows, rendered by headless Chrome.
# ---------------------------------------------------------------------------
PDF_CSS_A4 = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 210mm; height: 297mm; }
body { font-family: 'Noto Naskh Arabic', serif; color: #1b2b26; direction: rtl;
       background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.sheet { width: 210mm; height: 297mm; padding: 10mm 10mm 8mm; display: flex; flex-direction: column; }
.head { background: #0d4a3a; color: #fff; border-radius: 4mm; padding: 5mm 7mm 4.5mm; }
.head .brand { font-family: 'Noto Sans Arabic', sans-serif; font-size: 8.5pt; opacity: .82; letter-spacing: .3px; }
.head h1 { font-family: 'Noto Sans Arabic', sans-serif; font-size: 19pt; font-weight: 700; margin-top: 1.2mm; line-height: 1.15; }
.head .sub { font-size: 10.5pt; opacity: .95; margin-top: 0.8mm; }
.head .gold { margin-top: 1.6mm; font-size: 10pt; color: #f0d68a; font-family: 'Noto Sans Arabic', sans-serif; }
table { width: 100%; border-collapse: collapse; margin-top: 3mm; font-size: 9.8pt; line-height: 1.1; }
thead th { background: #0d4a3a; color: #fff; font-family: 'Noto Sans Arabic', sans-serif;
           font-size: 8.4pt; font-weight: 600; padding: 1.5mm 1mm; border: .3mm solid #0d4a3a; line-height: 1.1; }
tbody td { padding: 1.15mm 1mm; text-align: center; border: .25mm solid #dfe6e2; }
tbody tr:nth-child(even) td { background: #f5f8f6; }
tbody tr.first td { background: #eef6f1; font-weight: 700; }
tbody tr.last10 td:first-child { color: #8a6d1f; font-weight: 700; }
tbody tr.last10 td { background: #fdf8ea; }
tbody tr.last10:nth-child(even) td { background: #faf3dd; }
td.day { font-family: 'Noto Sans Arabic', sans-serif; font-size: 8.8pt; }
td.hi { color: #0d4a3a; font-weight: 700; }
.stats { display: flex; gap: 2.5mm; margin-top: 3mm; }
.stat { flex: 1; border: .3mm solid #dfe6e2; border-radius: 2.5mm; padding: 2mm 2mm 1.6mm; text-align: center; background: #f7faf8; }
.stat b { display: block; font-family: 'Noto Sans Arabic', sans-serif; font-size: 12pt; color: #0d4a3a; line-height: 1.2; }
.stat span { display: block; font-size: 7.6pt; color: #5a6b63; margin-top: .8mm; }
.foot { margin-top: auto; padding-top: 3mm; border-top: .3mm solid #dfe6e2; font-size: 8.4pt; color: #4a5b54;
        display: flex; justify-content: space-between; gap: 6mm; }
.foot .note { max-width: 118mm; line-height: 1.5; }
.foot .url { font-family: 'Noto Sans Arabic', sans-serif; font-size: 8.2pt; color: #0d4a3a; direction: ltr; }
"""

PDF_CSS_A5 = """
@page { size: A5; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 148mm; }
body { font-family: 'Noto Naskh Arabic', serif; color: #1b2b26; direction: rtl;
       background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.sheet { width: 148mm; height: 210mm; padding: 7mm 7mm 6mm; display: flex; flex-direction: column;
         page-break-after: always; }
.sheet:last-child { page-break-after: auto; }
.head { background: #0d4a3a; color: #fff; border-radius: 3mm; padding: 4mm 5mm; }
.head .brand { font-family: 'Noto Sans Arabic', sans-serif; font-size: 7.5pt; opacity: .82; }
.head h1 { font-family: 'Noto Sans Arabic', sans-serif; font-size: 14pt; margin-top: 1mm; }
.head .sub { font-size: 9pt; opacity: .95; }
table { width: 100%; border-collapse: collapse; margin-top: 3mm; font-size: 11.5pt; }
thead th { background: #0d4a3a; color: #fff; font-family: 'Noto Sans Arabic', sans-serif;
           font-size: 8.6pt; padding: 2mm 1mm; border: .3mm solid #0d4a3a; }
tbody td { padding: 1.7mm 1mm; text-align: center; border: .25mm solid #dfe6e2; }
tbody tr:nth-child(even) td { background: #f5f8f6; }
tbody tr.last10 td { background: #fdf8ea; }
td.hi { color: #0d4a3a; font-weight: 700; }
.stats { display: flex; gap: 2.5mm; margin-top: 3mm; }
.stat { flex: 1; border: .3mm solid #dfe6e2; border-radius: 2.5mm; padding: 2mm 2mm 1.6mm; text-align: center; background: #f7faf8; }
.stat b { display: block; font-family: 'Noto Sans Arabic', sans-serif; font-size: 12pt; color: #0d4a3a; line-height: 1.2; }
.stat span { display: block; font-size: 7.6pt; color: #5a6b63; margin-top: .8mm; }
.foot { margin-top: auto; padding-top: 2mm; border-top: .3mm solid #dfe6e2; font-size: 7.4pt; color: #4a5b54; line-height: 1.5; }
.foot .url { font-family: 'Noto Sans Arabic', sans-serif; color: #0d4a3a; direction: ltr; }
"""


def pdf_html(slug, f, variant):
    rows = f["rows"]
    if variant == "a4":
        body = []
        for r in rows:
            cls = " ".join(x for x in ("first" if r["n"] == 1 else "",
                                       "last10" if r["n"] >= 20 else "") if x)
            body.append(
                f'<tr class="{cls}"><td class="day">{ar(r["n"])}</td>'
                f'<td>{short_date(r["date"])}</td>'
                f'<td class="hi">{r["fajr"]}</td><td>{r["sunrise"]}</td>'
                f'<td>{r["dhuhr"]}</td><td>{r["asr"]}</td>'
                f'<td class="hi">{r["maghrib"]}</td><td>{r["isha"]}</td></tr>')
        table = ('<table><thead><tr><th>اليوم</th><th>التاريخ</th><th>الإمساك (الفجر)</th>'
                 '<th>الشروق</th><th>الظهر</th><th>العصر</th><th>الإفطار (المغرب)</th><th>العشاء</th>'
                 '</tr></thead><tbody>' + "".join(body) + '</tbody></table>')
        return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>{PDF_CSS_A4}</style></head><body><div class="sheet">
<div class="head"><div class="brand">مواقيت الصلاة في السعودية</div>
<h1>إمساكية رمضان 1448هـ</h1>
<div class="sub">{f['name']} · {f['region']}</div>
<div class="gold">8 فبراير – 8 مارس 2027 · تقويم أم القرى</div></div>
<div class="stats">
<div class="stat"><b>{f['iftar1']}</b><span>إفطار أول يوم</span></div>
<div class="stat"><b>{f['iftar29']}</b><span>إفطار آخر يوم</span></div>
<div class="stat"><b>{f['fast1']}</b><span>مدة الصيام أول يوم</span></div>
<div class="stat"><b>{f['fast29']}</b><span>مدة الصيام آخر يوم</span></div>
</div>
{table}
<div class="foot"><div class="note">الأوقات بتوقيت السعودية وحسب تقويم أم القرى، والعشاء بعد المغرب بمئة وعشرين دقيقة في رمضان.
{ASR_NOTE} بداية الشهر ونهايته تتبعان إعلان الجهات الشرعية برؤية الهلال.</div>
<div class="url">prayertimessaudi.com</div></div>
</div></body></html>"""
    # phone variant: two sheets, four columns, big type
    sheets = []
    chunks = [rows[:15], rows[15:]]
    for idx, chunk in enumerate(chunks):
        body = []
        for r in chunk:
            cls = "last10" if r["n"] >= 20 else ""
            body.append(f'<tr class="{cls}"><td class="day">{ar(r["n"])}</td>'
                        f'<td>{short_date(r["date"])}</td>'
                        f'<td class="hi">{r["fajr"]}</td><td class="hi">{r["maghrib"]}</td></tr>')
        part = "1 من 2" if idx == 0 else "2 من 2"
        table = ('<table><thead><tr><th>اليوم</th><th>التاريخ</th><th>الإمساك</th><th>الإفطار</th>'
                 '</tr></thead><tbody>' + "".join(body) + '</tbody></table>')
        sheets.append(f"""<div class="sheet"><div class="head">
<div class="brand">مواقيت الصلاة في السعودية · {part}</div>
<h1>إمساكية رمضان 1448 · {f['name']}</h1>
<div class="sub">8 فبراير – 8 مارس 2027 · أم القرى</div></div>{table}
<div class="foot">الإمساك = الفجر، والإفطار = المغرب. {ASR_NOTE}
<span class="url">prayertimessaudi.com</span></div></div>""")
    return ('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
            f'<style>{PDF_CSS_A5}</style></head><body>' + "".join(sheets) + '</body></html>')


def render_pdf(html_path, pdf_path):
    subprocess.run([
        "google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
        "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw",
        "--virtual-time-budget=4000", f"--print-to-pdf={pdf_path}",
        "file://" + html_path,
    ], check=True, capture_output=True, timeout=180)


# ---------------------------------------------------------------------------
# HTML pages
# ---------------------------------------------------------------------------
def page_date(slug):
    """A page's own last-change date: keep the date it already carries, else today in Riyadh."""
    p = os.path.join(ROOT, f"ramadan-imsakiya-{slug}.html")
    if os.path.exists(p):
        m = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})"', open(p, encoding="utf-8").read())
        if m:
            return m.group(1)
    return str(_ns["TODAY"])


def page(slug, f):
    head = open(os.path.join(ROOT, "scripts", "_shell_head.html"), encoding="utf-8").read()
    foot = open(os.path.join(ROOT, "scripts", "_shell_foot.html"), encoding="utf-8").read()
    url = f"{SITE}/ramadan-imsakiya-{slug}.html"
    pd = page_date(slug)
    title = f"إمساكية رمضان 1448 في {f['name']}: أوقات الإمساك والإفطار"
    desc = (f"إمساكية رمضان 1448 في {f['name']} كاملة: الإمساك والإفطار لكل يوم من ٨ فبراير لـ٨ مارس ٢٠٢٧ "
            f"بتقويم أم القرى، مع ملف PDF للطباعة ونسخة للموبايل.")
    head = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", head, flags=re.S)
    head = re.sub(r'<meta name="description" content=".*?">',
                  f'<meta name="description" content="{desc}">', head, count=1, flags=re.S)
    head = re.sub(r'<link rel="canonical" href=".*?">',
                  f'<link rel="canonical" href="{url}">', head, count=1)
    head = re.sub(r'<meta property="og:url" content=".*?">', f'<meta property="og:url" content="{url}">', head)
    head = re.sub(r'<meta property="og:title" content=".*?">',
                  f'<meta property="og:title" content="{title}">', head, count=1)
    head = re.sub(r'<meta property="og:description" content=".*?">',
                  f'<meta property="og:description" content="{desc}">', head, count=1)
    head = re.sub(r'<meta name="twitter:title" content=".*?">',
                  f'<meta name="twitter:title" content="{title}">', head, count=1)
    head = re.sub(r'<meta name="twitter:description" content=".*?">',
                  f'<meta name="twitter:description" content="{desc}">', head, count=1)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', "", head, flags=re.S)
    ld_objs = [
        {"@context": "https://schema.org", "@type": "Article",
         "headline": title, "inLanguage": "ar",
         "description": desc, "url": url,
         "datePublished": pd, "dateModified": str(_ns["TODAY"]),
         "author": {"@id": "https://prayertimessaudi.com/#org"},
         "publisher": {"@id": "https://prayertimessaudi.com/#org"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "إمساكية رمضان", "item": SITE + "/ramadan-imsakiya.html"},
            {"@type": "ListItem", "position": 3, "name": f["name"], "item": url}]},
        {'@context': 'https://schema.org', '@type': 'Organization', '@id': 'https://prayertimessaudi.com/#org', 'name': 'مواقيت الصلاة', 'url': 'https://prayertimessaudi.com/', 'logo': 'https://prayertimessaudi.com/android-chrome-512x512.png'},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f"إمتى يبدأ رمضان ١٤٤٨ في {f['name']}؟",
             "acceptedAnswer": {"@type": "Answer", "text": "بحسب تقويم أم القرى يبدأ ٨ فبراير ٢٠٢٧، والبداية الفعلية تتبع إعلان الجهات الشرعية برؤية الهلال."}},
            {"@type": "Question", "name": f"إمتى الإفطار في أول يوم رمضان في {f['name']}؟",
             "acceptedAnswer": {"@type": "Answer", "text": f"مغرب أول يوم {f['iftar1']} بتوقيت السعودية، والصيام فيه حوالي {f['fast1']}."}},
            ({"@type": "Question", "name": "هل إمساكية الرياض تصلح لمدينة أخرى؟",
              "acceptedAnswer": {"@type": "Answer", "text": "لا، المواقيت تختلف من مدينة لمدينة بحسب خط الطول والعرض، فاستخدم إمساكية مدينتك من صفحة إمساكية رمضان."}}
             if f['name'] == "الرياض" else
             {"@type": "Question", "name": f"هل أوقات {f['name']} تختلف عن الرياض؟",
              "acceptedAnswer": {"@type": "Answer", "text": f"أيوه، الإفطار في {f['name']} يفرق عن الرياض بحوالي {f['delta']} دقيقة في أول يوم."}})]},
    ]
    # the Article's image comes from the city's own photo, when the city has one: the
    # structured-data pass added it to these pages by hand and a regeneration dropped it.
    # Bish has no photo of its own and carried the Ramadan cover; keep that fallback.
    _img = os.path.join(ROOT, "assets", "img", f"city-{slug}.webp")
    ld_objs[0]["image"] = (f"{SITE}/assets/img/city-{slug}.webp" if os.path.exists(_img)
                           else f"{SITE}/blog/images/cover-ramadan.jpg")
    head = head.replace("</head>", "".join(
        f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in ld_objs) + "</head>")
    # the FAQ in the JSON-LD must also be visible on the page: Google requires it,
    # and markup alone is a guideline violation. Built from the same object so the
    # two can never drift.
    _faq = [o for o in ld_objs if o.get("@type") == "FAQPage"][0]["mainEntity"]
    faq_section = "<section>\n<h2>أسئلة شائعة</h2>\n" + "\n".join(
        '<h3>%s</h3>\n<p>%s</p>' % (q["name"], q["acceptedAnswer"]["text"]) for q in _faq) + "\n</section>\n"

    a4 = f"/downloads/imsakiyat-ramadan-1448-{slug}-a4.pdf"
    mob = f"/downloads/imsakiyat-ramadan-1448-{slug}-mobile.pdf"
    rows_html = []
    for r in f["rows"]:
        cls = " ".join(x for x in ("first" if r["n"] == 1 else "",
                                   "last10" if r["n"] >= 20 else "") if x)
        rows_html.append(f'<tr class="{cls}"><td>{ar(r["n"])}</td><td>{short_date(r["date"])}</td>'
                         f'<td>{r["fajr"]}</td><td>{r["sunrise"]}</td><td>{r["dhuhr"]}</td>'
                         f'<td>{r["asr"]}</td><td>{r["maghrib"]}</td><td>{r["isha"]}</td></tr>')
    others = [s for s in CITIES if s != slug][:1]
    other_links = " ".join(
        f'<li><a href="/ramadan-imsakiya-{s}.html">إمساكية رمضان 1448 في {META[s]["name"]}</a></li>' for s in others)

    return head + f"""<main id="main">
<article>
<nav class="breadcrumb" aria-label="مسار التنقل"><ol><li><a href="{SITE}/">الرئيسية</a></li><li><a href="{SITE}/ramadan-imsakiya.html">إمساكية رمضان</a></li><li aria-current="page">إمساكية {f['name']}</li></ol></nav>
<h1>إمساكية رمضان 1448 في {f['name']}</h1>
<p class="date-line">آخر تحديث: <time datetime="{pd}">{pd}</time></p>
<p class="lead">{fill(PROSE[slug]['intro'], f)}</p>

<section class="tool" id="download">
<h2>حمّل الإمساكية PDF</h2>
<p>{DOWNLOAD_BLURB[slug]}</p>
<p><a class="tb-btn" href="{a4}" download>تحميل نسخة A4 للطباعة</a>
<a class="tb-btn" href="{mob}" download>تحميل نسخة الموبايل</a></p>
</section>

<section>
<h2>جدول إمساكية رمضان 1448 في {f['name']}</h2>
<div class="table-wrap"><table>
<caption>إمساكية رمضان 1448 في {f['name']} حسب تقويم أم القرى</caption>
<thead><tr><th>اليوم</th><th>التاريخ</th><th>الفجر (بدء الإمساك)</th><th>الشروق</th><th>الظهر</th><th>العصر</th><th>المغرب (الإفطار)</th><th>العشاء</th></tr></thead>
<tbody>{''.join(rows_html)}</tbody></table></div>
</section>

<section>
<h2>أرقام الشهر في {f['name']}</h2>
<div class="table-wrap"><table>
<thead><tr><th>البند</th><th>القيمة</th></tr></thead>
<tbody>
<tr><td>أول يوم (١ رمضان)</td><td>{long_date(START)} — إمساك {f['fajr1']}، إفطار {f['iftar1']}</td></tr>
<tr><td>آخر يوم (٢٩ رمضان)</td><td>{long_date(START + datetime.timedelta(days=DAYS - 1))} — إفطار {f['iftar29']}، عشاء {f['isha29']}</td></tr>
<tr><td>مدة الصيام في أول يوم</td><td>{f['fast1']}</td></tr>
<tr><td>مدة الصيام في آخر يوم</td><td>{f['fast29']}</td></tr>
<tr><td>طول النهار في أول يوم (من الشروق للمغرب)</td><td>{f['day1']}</td></tr>
<tr><td>طول النهار في آخر يوم</td><td>{f['day29']}</td></tr>
<tr><td>زيادة النهار خلال الشهر</td><td>{f['daygrow']} دقيقة</td></tr>
<tr><td>تحرك الإفطار خلال الشهر</td><td>{f['spread']} دقيقة</td></tr>
<tr><td>{f['vs_label']}</td><td>{f['vs_val']} دقيقة</td></tr>
</tbody></table></div>
</section>

<section>
<h2>كلام عن التوقيت في {f['name']}</h2>
<p>{fill(PROSE[slug]['local'], f)}</p>
<p>{fill(PROSE[slug]['close'], f)}</p>
</section>

<section>
<h2>ملاحظة عملية قبل ما تعتمد الجدول</h2>
<p>{NOTES[slug]}</p>
<p>{SHARED_NOTE}</p>
</section>

<section>
<h2>صفحات قريبة</h2>
<ul>
<li><a href="/ramadan-imsakiya.html">إمساكية رمضان لكل مدن السعودية</a></li>
<li><a href="/prayer-times-{slug}.html">مواقيت الصلاة اليوم في {f['name']}</a></li>
{other_links}
</ul>
</section>
{faq_section}
</article>
</main>""" + foot


# --- cities added 2026-12-16: next three in the deepening queue by 28-day impressions
CITIES += ["yanbu", "taif", "al-ahmar"]

PROSE.update({
"yanbu": {
 "intro": "ينبع على ساحل البحر الأحمر في منطقة المدينة المنورة، وإفطارها في أول يوم {iftar1}، أي بعد الرياض بحوالي {delta} دقيقة. الصيام في أول يوم {fast1}، وآخر يوم {fast29} مع إفطار {iftar29}.",
 "local": "الإفطار في ينبع بيتأخر عن المدينة المنورة بحوالي 7 دقايق في أول يوم، والفرق بين أول الشهر وآخره عندنا حوالي {spread} دقيقة، وفترة السحور في أول يوم حوالي {suhoor} دقيقة بين الفجر والشروق.",
 "close": "الرطوبة على الساحل بتخلي العطش أشد من رقم الصيام، فأهل ينبع بيفطروا على مياه وتمر قبل المغرب وبعدها يصلوا. الأرقام هنا محسوبة بطريقة أم القرى زي باقي صفحات الموقع.",
},
"taif": {
 "intro": "الطائف في منطقة مكة المكرمة على ارتفاع عالٍ، وإفطارها في أول يوم {iftar1}، أي بعد الرياض بحوالي {delta} دقيقة. الصيام في أول يوم {fast1}، وآخر يوم {fast29} مع إفطار {iftar29}.",
 "local": "الإفطار في الطائف بيسبق مكة المكرمة بحوالي 3 دقايق في أول يوم، والفرق بين أول الشهر وآخره عندنا حوالي {spread} دقيقة بس، وفترة السحور في أول يوم حوالي {suhoor} دقيقة.",
 "close": "لو انت في الطائف وماشي لمكة أو جدة، خد بالك إن الإفطار عندهم بيتأخر عنك شوية، فمتستخدمش إمساكية الطائف وانت في الساحل. الأرقام محسوبة بطريقة أم القرى.",
},
"al-ahmar": {
 "intro": "الأحمر في منطقة الرياض، وإفطاره في أول يوم {iftar1}، أي بعد الرياض بحوالي {delta} دقيقة. الصيام في أول يوم {fast1}، وآخر يوم {fast29} مع إفطار {iftar29}.",
 "local": "الإفطار في الأحمر بيتأخر عن الرياض بحوالي 5 دقايق، وعن الخرج بحوالي 7 دقايق في أول يوم. الفرق بين أول الشهر وآخره عندنا حوالي {spread} دقيقة، وفترة السحور حوالي {suhoor} دقيقة.",
 "close": "الأحمر قريب من الرياض في التوقيت، فالفرق بينهم دقايق مش نص ساعة، لكن لو بتفطر على إمساكية الرياض كل يوم فالتراكم بيفرق في آخر الشهر. الأرقام محسوبة بطريقة أم القرى.",
},
})

DOWNLOAD_BLURB.update({
 "yanbu": "نسخة ينبع للطباعة على ورقة A4 واحدة، ومعاها نسخة موبايل بعمودين كبار تقراها من غير تكبير.",
 "taif": "اطبع إمساكية الطائف على A4 وعلّقها، أو نزّل نسخة الموبايل بخط كبير تنفع وانت في المسجد.",
 "al-ahmar": "نسخة الأحمر للطباعة على A4، ونسخة موبايل مختصرة فيها الإمساك والإفطار بس.",
})

NOTES.update({
 "yanbu": "ينبع والمدينة المنورة بينهم دقايق في أول الشهر، لكن الفرق بيكبر في آخره، فلو بتتنقل بينهم راجع الإمساكية كل أسبوع.",
 "taif": "الطائف أعلى من مكة، وإفطارها بيسبقها بدقايق؛ فلو صايم في الطائف ومفطر في مكة في نفس اليوم غيّر التوقيت.",
 "al-ahmar": "الأحمر والخرج متقاربين (7 دقايق)، فأي إمساكية للاتنين تنفع مع مراجعة الفرق، ومتستخدمش إمساكية الرياض وانت في الأحمر من غير حساب الدقايق.",
})

# --- cities added 2026-12-15: top of the deepening queue by 28-day impressions
CITIES += ["duba", "jazan", "tabarjal"]

PROSE.update({
"duba": {
 "intro": "ضباء على ساحل البحر الأحمر في منطقة تبوك، قريبة من حدود الأردن، فإفطارها من آخر الإفطارات في القائمة: {iftar1} في أول يوم، أي بعد الرياض بحوالي {delta} دقيقة. الصيام في أول يوم {fast1}، وبيوصل في آخر يوم لـ{fast29} مع إفطار {iftar29}.",
 "local": "الإفطار في ضباء بيتأخر عن تبوك بحوالي 5 دقايق في أول يوم، وعن أملج بحوالي 4 دقايق، فلو انت على الساحل الشمالي متستخدمش إمساكية تبوك وخلاص. الفرق بين أول الشهر وآخره عندنا حوالي {spread} دقيقة، وفترة السحور في أول يوم حوالي {suhoor} دقيقة.",
 "close": "الرطوبة على الساحل بتخلي العطش أشد من رقم الصيام نفسه، فأهل ضباء بيفطروا على مياه وتمر قبل أي أكل وبعدين يصلوا المغرب. الأرقام هنا محسوبة بطريقة أم القرى زي باقي صفحات الموقع.",
},
"jazan": {
 "intro": "جازان في أقصى الجنوب الغربي على البحر الأحمر، وإفطارها في أول يوم {iftar1}، أي بعد الرياض بحوالي {delta} دقيقة. الصيام في أول يوم {fast1}، وآخر يوم {fast29} مع إفطار {iftar29}.",
 "local": "الإفطار في جازان قريب جدًا من أبها (دقيقة واحدة في أول يوم)، لكنه يتأخر عن شرورة بحوالي 19 دقيقة. الفرق بين أول الشهر وآخره عندنا حوالي {spread} دقيقة بس، وده من أقصر الفروق في القائمة.",
 "close": "الصيام في جازان من أطول الصيامات في القائمة، وفترة السحور في أول يوم حوالي {suhoor} دقيقة، فمتأخرش السحور لآخر دقيقة. الأرقام محسوبة بطريقة أم القرى زي باقي صفحات الموقع.",
},
"tabarjal": {
 "intro": "طبرجل في منطقة الجوف شمال المملكة، وإفطارها في أول يوم {iftar1}، أي بعد الرياض بحوالي {delta} دقيقة. الصيام في أول يوم {fast1}، وآخر يوم {fast29} مع إفطار {iftar29}.",
 "local": "الإفطار في طبرجل بيتأخر عن سكاكا بحوالي 7 دقايق، وعن حائل بحوالي 10 دقايق، وقريب جدًا من القريات (دقيقتين بس). الفرق بين أول الشهر وآخره عندنا حوالي {spread} دقيقة.",
 "close": "الصيام في طبرجل من أقصر الصيامات في القائمة ({fast1} في أول يوم)، وفترة السحور حوالي {suhoor} دقيقة، فالسحور فيها مش مضغوط زي المدن اللي نهارها أطول.",
},
})

DOWNLOAD_BLURB.update({
 "duba": "نسخة ضباء للطباعة على ورقة A4 واحدة، ومعاها نسخة موبايل بعمودين كبار تقراها من غير تكبير.",
 "jazan": "نسخة جازان للطباعة على A4، ونسخة تانية للموبايل بخط كبير تنفع وانت في المسجد.",
 "tabarjal": "اطبع إمساكية طبرجل على A4 وعلّقها، أو نزّل نسخة الموبايل اللي بتفتحها بضغطة.",
})

NOTES.update({
 "duba": "لو انت في ضباء ومسافر للوجه أو أملج، خد نسخة مطبوعة معاك، لأن الفرق بين الساحل والمدن الداخلية ممكن يخليك تفطر متأخر.",
 "jazan": "جازان وأبها في نفس الدقيقة تقريبًا في أول يوم، لكن الفرق بينهم بيكبر في آخر الشهر، فلو بتتنقل بينهم راجع الإمساكية كل أسبوع.",
 "tabarjal": "طبرجل والقريات متقاربين جدًا في التوقيت (دقيقتين في أول يوم)، فإمساكية واحدة تنفع للاتنين مع مراجعة الفرق.",
})


# ---------------------------------------------------------------------------
# The hub: one table for every city, the first day of Ramadan, and each city's own
# PDF. Written between markers, so a re-run replaces the block instead of adding one,
# and the dates move only when the block itself changes.
# ---------------------------------------------------------------------------
REGION_ORDER = ["المنطقة الشرقية", "منطقة الباحة", "منطقة الجوف", "منطقة الحدود الشمالية",
                "منطقة الرياض", "منطقة القصيم", "منطقة المدينة المنورة", "منطقة تبوك",
                "منطقة جازان", "منطقة حائل", "منطقة عسير", "منطقة مكة المكرمة", "منطقة نجران"]
HUB_PATH = os.path.join(ROOT, "ramadan-imsakiya.html")
HUB_START = "<!--ALL-CITIES:START-->"
HUB_END = "<!--ALL-CITIES:END-->"
HUB_ANCHOR = "<h2>إمساكية رمضان 1448 في مدن السعودية</h2>"


def all_cities_block():
    order = {r: i for i, r in enumerate(REGION_ORDER)}
    slugs = sorted(META, key=lambda s: (order.get(META[s].get("region"), 99), META[s]["name"]))
    rows = []
    for slug in slugs:
        c = META[slug]
        r = build_rows(slug)[0]
        if slug in CITIES:
            name = '<a href="/ramadan-imsakiya-%s.html">%s</a>' % (slug, c["name"])
        else:
            name = '<a href="/prayer-times-%s.html#ramadan-1448">%s</a>' % (slug, c["name"])
        links = []
        for suffix, label in (("a4", "A4"), ("mobile", "موبايل")):
            rel = "downloads/imsakiyat-ramadan-1448-%s-%s.pdf" % (slug, suffix)
            if os.path.exists(os.path.join(ROOT, rel)):
                links.append('<a href="/%s" download>%s</a>' % (rel, label))
        rows.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            name, c.get("region") or "", r["fajr"], r["maghrib"], " · ".join(links) or "—"))
    return (HUB_START + '<section id="all-cities">'
            '<h2>جدول إمساكية رمضان 1448 في كل المدن</h2>'
            '<p>الجدول ده فيه %d مدينة، والأوقات فيه لأول يوم في رمضان ١٤٤٨، '
            '<strong>%s</strong>، بتوقيت السعودية (UTC+3) حسب تقويم أم القرى. '
            'الإمساك هنا هو وقت الفجر نفسه، والمغرب هو الإفطار. '
            'كل مدينة ليها ملف PDF للطباعة ونسخة للموبايل.</p>'
            '<div class="table-wrap"><table>'
            '<caption>الإمساك والإفطار في أول يوم رمضان 1448 في مدن السعودية</caption>'
            '<thead><tr><th scope="col">المدينة</th><th scope="col">المنطقة</th>'
            '<th scope="col">الإمساك (الفجر)</th><th scope="col">المغرب (الإفطار)</th>'
            '<th scope="col">ملف PDF</th></tr></thead><tbody>\n%s\n</tbody></table></div>'
            '</section>' % (len(slugs), long_date(START), "\n".join(rows)) + HUB_END)


def update_hub():
    if not os.path.exists(HUB_PATH):
        print("hub page missing:", HUB_PATH)
        return
    s = open(HUB_PATH, encoding="utf-8").read()
    block = all_cities_block()
    if HUB_START in s and HUB_END in s:
        old = re.search(re.escape(HUB_START) + r".*?" + re.escape(HUB_END), s, flags=re.S).group(0)
        s2 = s.replace(old, block)
    else:
        i = s.find(HUB_ANCHOR)
        if i < 0:
            print("hub anchor not found: all-cities table not written")
            return
        j = s.find("</p>", i)
        j = (j + 4) if j > 0 else (i + len(HUB_ANCHOR))
        s2 = s[:j] + "\n" + block + s[j:]
    if s2 == s:
        print("hub all-cities table already current:", block.count("<tr><td>"), "cities")
        return
    # the block changed, so this page's visible content changed: its own date moves, and
    # with it the lastmod of the one sitemap entry that carries the hub (articles.xml)
    iso = str(_ns["TODAY"])
    s2 = re.sub(r'<time datetime="\d{4}-\d{2}-\d{2}">\d{4}-\d{2}-\d{2}',
                '<time datetime="%s">%s' % (iso, iso), s2, count=1)
    s2 = re.sub(r'"dateModified"\s*:\s*"\d{4}-\d{2}-\d{2}"', '"dateModified": "%s"' % iso, s2)
    open(HUB_PATH, "w", encoding="utf-8").write(s2)
    print("hub all-cities table written:", block.count("<tr><td>"), "cities, dated", iso)
    art = os.path.join(ROOT, "articles.xml")
    if os.path.exists(art):
        a = open(art, encoding="utf-8").read()
        pat = re.compile(r"(<url><loc>https://prayertimessaudi\.com/ramadan-imsakiya\.html</loc><lastmod>)"
                         r"[0-9-]*(</lastmod></url>)")
        if pat.search(a):
            a2 = pat.sub(lambda m: m.group(1) + iso + m.group(2), a)
            if a2 != a:
                open(art, "w", encoding="utf-8").write(a2)
                print("articles.xml: hub lastmod ->", iso)


def main():
    slugs = sys.argv[1:] or CITIES
    os.makedirs(os.path.join(ROOT, "downloads"), exist_ok=True)
    tmp = "/tmp/print"
    os.makedirs(tmp, exist_ok=True)
    pdf_only = os.environ.get("PDF_ONLY") == "1"
    for slug in slugs:
        f = facts(slug)
        if not pdf_only:
            html = page(slug, f)
            with open(os.path.join(ROOT, f"ramadan-imsakiya-{slug}.html"), "w", encoding="utf-8") as fh:
                fh.write(html)
        for variant, suffix in (() if os.environ.get("SKIP_PDF") else (("a4", "a4"), ("mobile", "mobile"))):
            hp = os.path.join(tmp, f"{slug}-{suffix}.html")
            with open(hp, "w", encoding="utf-8") as fh:
                fh.write(pdf_html(slug, f, variant))
            pp = os.path.join(ROOT, "downloads", f"imsakiyat-ramadan-1448-{slug}-{suffix}.pdf")
            render_pdf(hp, pp)
            print(f"{slug:16s} {suffix:6s} {os.path.getsize(pp)//1024:5d} KB")
        if not pdf_only:
            print(f"{slug:16s} page written")
    if not pdf_only:
        update_hub()


if __name__ == "__main__":
    main()
