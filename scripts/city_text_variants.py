#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make the six boilerplate sentences on every city page city-specific.

Each replacement carries the city's own name, region and coordinates from
scripts/cities-meta.json, so no two pages share the same sentence. The site
line ("مواقيت الصلاة في مدن ومحافظات المملكة...") is structural and is left
alone on purpose.

Idempotent: a page that already carries its variant is skipped.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = json.load(open(os.path.join(ROOT, "scripts", "cities-meta.json"), encoding="utf-8"))


def variants(c):
    n = c["name"]
    region = c.get("region") or ""
    lat = c["lat"]
    lon = c["lon"]
    return [
        ("يبدأ الفجر عند زاوية 18.5 درجة تحت الأفق، ويكون العشاء بعد المغرب بتسعين دقيقة، وتصبح المدة مئة وعشرين دقيقة في شهر رمضان.",
         "في %s يبدأ الفجر عند زاوية 18.5 درجة تحت الأفق، والعشاء بعد المغرب بتسعين دقيقة، ويصبح الفاصل مئة وعشرين دقيقة في رمضان؛ والحساب هنا على خط عرض %.4f درجة شمالًا." % (n, lat)),
        ("ما طريقة حساب أوقات الصلاة في هذه الصفحة؟",
         "كيف تُحسب مواقيت الصلاة في %s؟" % n),
        ("تُحسب هذه الأوقات بتقويم أم القرى المعتمد في المملكة، وتتغير بضع دقائق من يوم لآخر، ولذلك تُحدَّث الصفحة كل يوم.",
         "أوقات %s محسوبة بتقويم أم القرى المعتمد في المملكة، وتتغير بضع دقائق من يوم لآخر، ولذلك تُحدَّث صفحة %s كل يوم." % (n, n)),
        ("تعتمد الصفحة تقويم أم القرى، وهو التقويم الرسمي في المملكة العربية السعودية.",
         "تعتمد صفحة %s%s تقويم أم القرى، التقويم الرسمي في المملكة، على إحداثيات %.4f شمالًا و%.4f شرقًا." % (n, (" (%s)" % region) if region else "", lat, lon)),
        ("نفس المواقيت اللي في الصفحة، في ملفات تقدر تحتفظ بيها أو تطبعها.",
         "ملفات %s جاهزة للتحميل: PDF بمقاس A4 ومقاس موبايل، وملف تقويم .ics لتحمله على تليفونك." % n),
        ("الأرقام محسوبة من إحداثيات كل مدينة على تقويم أم القرى، والفروق بتتغيّر شوية على مدار السنة.",
         "أرقام %s محسوبة من إحداثياتها (%.4f شمالًا، %.4f شرقًا) على تقويم أم القرى، والفروق مع المدن المجاورة بتتغيّر شوية على مدار السنة." % (n, lat, lon)),
    ]


def main(apply=False):
    changed = 0
    total_hits = 0
    for slug, c in META.items():
        p = os.path.join(ROOT, "prayer-times-%s.html" % slug)
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        orig = s
        hits = 0
        for old, new in variants(c):
            if old in s:
                hits += s.count(old)
                s = s.replace(old, new)
        if s != orig:
            changed += 1
            total_hits += hits
            if apply:
                open(p, "w", encoding="utf-8").write(s)
    print("pages changed: %d, replacements: %d, apply=%s" % (changed, total_hits, apply))


if __name__ == "__main__":
    main(apply="--apply" in sys.argv)
