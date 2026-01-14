import os
import sys
import random
import django
from decimal import Decimal

# Setup Django environment
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'housing_platform.settings')
django.setup()

from housing.models import House

CITIES = {
    'Qingdao': ['LiCang', 'ShiBei', 'ShiNan', 'LaoShan', 'ChengYang'],
    'Jinan': ['LiXia', 'ShiZhong', 'HuaiYin', 'TianQiao', 'LiCheng'],
}

COMMUNITIES = [
    'Ocean Garden', 'Sunny Bay', 'Green Park', 'Central Plaza', 'Blue Sky Heights',
    'Golden City', 'Royal Court', 'Future Town', 'Riverside Estate', 'Mountain View'
]

LAYOUTS = ['1室1厅', '2室1厅', '2室2厅', '3室1厅', '3室2厅', '4室2厅']

def generate_mock_data(count=3000):
    print(f"Generating {count} mock house records...")
    
    House.objects.all().delete()
    
    # Expanded Data Sources for Variety
    cities_data = {
        'Qingdao': ['LiCang', 'ShiBei', 'ShiNan', 'LaoShan', 'ChengYang', 'HuangDao', 'JiMo'],
        'Jinan': ['LiXia', 'ShiZhong', 'HuaiYin', 'TianQiao', 'LiCheng', 'ChangQing'],
        'Yantai': ['ZhiFu', 'FuShan', 'MuPing', 'LaiShan'],
        'Weifang': ['WeiCheng', 'KuiWen', 'FangZi', 'HanTing']
    }
    
    community_prefixes = ['Ocean', 'Sunny', 'Green', 'Central', 'Blue', 'Golden', 'Royal', 'Future', 'Noble', 'Happy']
    community_suffixes = ['Garden', 'Bay', 'Park', 'Plaza', 'Heights', 'City', 'Court', 'Town', 'Estate', 'Mansion']
    
    generated_communities = [f"{p} {s}" for p in community_prefixes for s in community_suffixes]

    for _ in range(count):
        city_name = random.choice(list(cities_data.keys()))
        district = random.choice(cities_data[city_name])
        community = random.choice(generated_communities)

        layout = random.choice(LAYOUTS)
        size = Decimal(random.randint(40, 200))
        
        # Base price per sqm based on district (simulated)
        base_price = 15000
        if district in ['ShiNan', 'LiXia']:
            base_price = 40000
        elif district in ['LaoShan', 'ShiZhong']:
            base_price = 30000
        elif district in ['ShiBei', 'LiCheng']:
            base_price = 22000
            
        unit_price = Decimal(base_price + random.randint(-5000, 5000))
        total_price = (unit_price * size) / 10000 # Wan
        
        house = House(
            title=f"{city_name} {district} {community} {layout} Good Condition",
            city=city_name,
            region=district,
            neighborhood="Central Area",
            community=community,
            total_price=round(total_price, 2),
            unit_price=round(unit_price, 2),
            layout=layout,
            size=size,
            direction=random.choice(['South', 'North', 'East', 'West', 'South-North']),
            floor=random.choice(['Low', 'Middle', 'High']),
            year_built=str(random.randint(1990, 2023)),
            url="http://example.com"
        )
        house.save()
        
    print("Done!")

if __name__ == "__main__":
    generate_mock_data()
