"""Hoteli 2 za mfano kwa majaribio ya mteja (data tu, hakuna badiliko la schema).

Inaendeshwa MARA MOJA kwa kila database (Django inakumbuka migrations), kwa hiyo mteja
akizifuta hazirudi kwenye deploy inayofuata. Inafanya kazi tu SAMPLE_HOTELS ikiwa imewekwa
(render.yaml) au ikiendeshwa kwenye Render (RENDER=true, chaguo-msingi 2), ili tests na dev
zisipate hoteli za ziada.
"""

import os

from django.db import migrations
from django.utils.text import slugify

SAMPLES = [
    ("Demo Beach Resort", "Nungwi"),
    ("Demo Stone Town Inn", "Stone Town"),
]


def create_samples(apps, schema_editor):
    default = "2" if os.environ.get("RENDER") else "0"
    count = int(os.environ.get("SAMPLE_HOTELS", default) or 0)
    if count <= 0:
        return
    from apps.hotels.models import new_qr_token

    Hotel = apps.get_model("hotels", "Hotel")
    for name, area in SAMPLES[:count]:
        if Hotel.objects.filter(name=name).exists():
            continue
        last = Hotel.objects.order_by("-id").values_list("ref_code", flat=True).first()
        number = int(last.rsplit("H", 1)[1]) + 1 if last else 1
        token = new_qr_token()
        while Hotel.objects.filter(qr_token=token).exists():
            token = new_qr_token()
        slug, n = slugify(name), 2
        while Hotel.objects.filter(slug=slug).exists():
            slug, n = f"{slugify(name)}-{n}", n + 1
        Hotel.objects.create(
            name=name, slug=slug, area=area, qr_token=token, ref_code=f"ZAD-H{number:03d}",
            welcome_message=f"Welcome to {name}! Your Zanzibar adventures start here.",
            notes="Sample hotel for testing. Edit it, pause it or delete it when you are ready.",
        )


class Migration(migrations.Migration):
    dependencies = [("hotels", "0001_initial")]
    operations = [migrations.RunPython(create_samples, migrations.RunPython.noop)]
