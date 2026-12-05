import glob
import os

from django.conf import settings
from django.core.management.base import BaseCommand

from admin_panel.models import Banner
from categories.models import Category
from offers.models import Offer
from product_collections.models import Collection
from products.models import ProductImage


def find_file(root, name):
    """DB name (with or without extension) -> real relative path under MEDIA_ROOT."""
    if not name:
        return None
    if os.path.isfile(os.path.join(root, name)):
        return name
    hits = sorted(
        h for h in glob.glob(glob.escape(os.path.join(root, name)) + ".*")
        if not h.endswith(".part")
    )
    if hits:
        return os.path.relpath(hits[0], root).replace("\\", "/")
    return None


class Command(BaseCommand):
    help = "Fix DB media names to match real files under MEDIA_ROOT. Dry run unless --apply."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **opts):
        root = str(settings.MEDIA_ROOT)
        apply = opts["apply"]

        # A) ImageField models: add the missing file extension
        for Model in (ProductImage, Collection, Offer):
            ok = fixed = missing = 0
            for obj in Model.objects.all():
                cur = obj.image.name if obj.image else ""
                if not cur:
                    continue
                rel = find_file(root, cur)
                if rel is None:
                    missing += 1
                    self.stdout.write(f"MISSING {Model.__name__} id={obj.pk} {cur}")
                elif rel == cur:
                    ok += 1
                else:
                    fixed += 1
                    if apply:
                        Model.objects.filter(pk=obj.pk).update(image=rel)
            self.stdout.write(f"{Model.__name__}: ok={ok} fix={fixed} missing={missing}")

        # B) Category / Banner: fill the new local fields from the Cloudinary public_id
        for Model, old, new in ((Category, "image", "image_local"),
                                (Banner, "video", "video_local")):
            done = fill = missing = 0
            for obj in Model.objects.all():
                if getattr(obj, new):
                    done += 1
                    continue
                res = getattr(obj, old)
                if not res:
                    continue
                rel = find_file(root, res.public_id)
                if rel is None:
                    missing += 1
                    self.stdout.write(f"MISSING {Model.__name__} id={obj.pk} {res.public_id}")
                    continue
                fill += 1
                if apply:
                    Model.objects.filter(pk=obj.pk).update(**{new: rel})
            self.stdout.write(f"{Model.__name__}: already={done} fill={fill} missing={missing}")

        self.stdout.write("APPLIED" if apply else "DRY RUN (nothing changed)")
