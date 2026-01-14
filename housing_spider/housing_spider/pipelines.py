import os
import sys
import django

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ['DJANGO_SETTINGS_MODULE'] = 'housing_platform.settings'
django.setup()

from housing.models import House

class HousingSpiderPipeline:
    def process_item(self, item, spider):
        # Normalize numeric types and save to Django Model
        from decimal import Decimal
        def to_decimal(val):
            try:
                return Decimal(str(val))
            except Exception:
                return Decimal(0)

        house = House(
            title=item.get('title') or '',
            city=item.get('city') or '',
            region=item.get('region') or '',
            community=item.get('community') or '',
            total_price=to_decimal(item.get('total_price')),
            unit_price=to_decimal(item.get('unit_price')),
            layout=item.get('layout') or '',
            size=to_decimal(item.get('size')),
            direction=item.get('direction') or None,
            floor=item.get('floor') or None,
            year_built=item.get('year_built') or None,
            url=item.get('url') or None
        )
        house.save()
        return item
