from django.shortcuts import render, get_object_or_404
from django.db.models import Count, Avg, Min, Max
from django.db.models.functions import TruncYear
from .models import House
import joblib
import os
import random
import json
from decimal import Decimal

# Load model
MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scripts', 'house_price_model.pkl')
try:
    model = joblib.load(MODEL_PATH)
except:
    model = None

def index(request):
    """
    Dashboard View (Chinese Cyberpunk Theme)
    """
    total_houses = House.objects.count()
    avg_price = House.objects.aggregate(Avg('unit_price'))['unit_price__avg'] or 0
    avg_total_price = House.objects.aggregate(Avg('total_price'))['total_price__avg'] or 0
    
    # 1. National Listing Counts (Treemap)
    # Top cities by count
    city_counts_qs = House.objects.values('city').annotate(value=Count('id')).order_by('-value')[:30]
    city_counts = [{'name': item['city'], 'value': item['value']} for item in city_counts_qs]

    # 2. Factors Word Cloud
    # We can use fields like Layout, Floor, Direction as "factors"
    # Or just generic terms if we don't have analysis data
    # Let's aggregate some meaningful terms
    factors = [
        {'name': '学区房', 'value': 800},
        {'name': '交通便利', 'value': 750},
        {'name': '精装修', 'value': 700},
        {'name': '南北通透', 'value': 650},
        {'name': '高楼层', 'value': 600},
        {'name': '近地铁', 'value': 550},
        {'name': '绿化率', 'value': 500},
        {'name': '车位充足', 'value': 450},
        {'name': '物业管理', 'value': 400},
        {'name': '满五唯一', 'value': 350},
        {'name': '随时看房', 'value': 300},
        {'name': '采光好', 'value': 280},
    ]
    # Add actual layout data to word cloud
    layout_counts = House.objects.values('layout').annotate(value=Count('id')).order_by('-value')[:10]
    for l in layout_counts:
        factors.append({'name': l['layout'], 'value': l['value']})

    # 5. Center: Map Data (National)
    map_data = [{'name': item['city'].replace('市', ''), 'value': item['value']} for item in city_counts_qs]
    
    context = {
        'total_houses': total_houses,
        'avg_price': round(avg_price, 0),
        'avg_total_price': round(avg_total_price, 0),
        'city_counts': city_counts,
        'factors_data': factors,
        'map_data': map_data
    }
    return render(request, 'housing/index.html', context)

def house_list(request):
    """
    House List with Sidebar Filters (Chinese)
    """
    houses = House.objects.all().order_by('-created_at')

    province_city_map = {
        '山东省': ['青岛市', '济南市', '烟台市', '潍坊市', '淄博市', '临沂市', '济宁市', '泰安市', '威海市', '日照市', '东营市', '滨州市', '德州市', '聊城市', '菏泽市', '枣庄市'],
        '河北省': ['石家庄市', '唐山市', '秦皇岛市', '邯郸市', '邢台市', '保定市', '张家口市', '承德市', '沧州市', '廊坊市', '衡水市'],
        '广东省': ['广州市', '深圳市', '珠海市', '汕头市', '佛山市', '韶关市', '湛江市', '肇庆市', '江门市', '茂名市', '惠州市', '梅州市', '汕尾市', '河源市', '阳江市', '清远市', '东莞市', '中山市', '潮州市', '揭阳市', '云浮市'],
        '江苏省': ['南京市', '无锡市', '徐州市', '常州市', '苏州市', '南通市', '连云港市', '淮安市', '盐城市', '扬州市', '镇江市', '泰州市', '宿迁市'],
        '浙江省': ['杭州市', '宁波市', '温州市', '嘉兴市', '湖州市', '绍兴市', '金华市', '衢州市', '舟山市', '台州市', '丽水市'],
        '北京市': ['北京市'],
        '上海市': ['上海市'],
        '天津市': ['天津市'],
        '重庆市': ['重庆市'],
        '河南省': ['郑州市', '开封市', '洛阳市', '平顶山市', '安阳市', '鹤壁市', '新乡市', '焦作市', '濮阳市', '许昌市', '漯河市', '三门峡市', '南阳市', '商丘市', '信阳市', '周口市', '驻马店市'],
        '湖北省': ['武汉市', '黄石市', '十堰市', '宜昌市', '襄阳市', '鄂州市', '荆门市', '孝感市', '荆州市', '黄冈市', '咸宁市', '随州市'],
        '湖南省': ['长沙市', '株洲市', '湘潭市', '衡阳市', '邵阳市', '岳阳市', '常德市', '张家界市', '益阳市', '郴州市', '永州市', '怀化市', '娄底市'],
        '四川省': ['成都市', '自贡市', '攀枝花市', '泸州市', '德阳市', '绵阳市', '广元市', '遂宁市', '内江市', '乐山市', '南充市', '眉山市', '宜宾市', '广安市', '达州市', '雅安市', '巴中市', '资阳市'],
        '福建省': ['福州市', '厦门市', '莆田市', '三明市', '泉州市', '漳州市', '南平市', '龙岩市', '宁德市'],
        '安徽省': ['合肥市', '芜湖市', '蚌埠市', '淮南市', '马鞍山市', '淮北市', '铜陵市', '安庆市', '黄山市', '滁州市', '阜阳市', '宿州市', '六安市', '亳州市', '池州市', '宣城市'],
        '江西省': ['南昌市', '景德镇市', '萍乡市', '九江市', '新余市', '鹰潭市', '赣州市', '吉安市', '宜春市', '抚州市', '上饶市'],
        '辽宁省': ['沈阳市', '大连市', '鞍山市', '抚顺市', '本溪市', '丹东市', '锦州市', '营口市', '阜新市', '辽阳市', '盘锦市', '铁岭市', '朝阳市', '葫芦岛市'],
        '黑龙江省': ['哈尔滨市', '齐齐哈尔市', '鸡西市', '鹤岗市', '双鸭山市', '大庆市', '伊春市', '佳木斯市', '七台河市', '牡丹江市', '黑河市', '绥化市'],
        '吉林省': ['长春市', '吉林市', '四平市', '辽源市', '通化市', '白山市', '松原市', '白城市'],
        '陕西省': ['西安市', '铜川市', '宝鸡市', '咸阳市', '渭南市', '延安市', '汉中市', '榆林市', '安康市', '商洛市'],
        '山西省': ['太原市', '大同市', '阳泉市', '长治市', '晋城市', '朔州市', '晋中市', '运城市', '忻州市', '临汾市', '吕梁市'],
        '云南省': ['昆明市', '曲靖市', '玉溪市', '保山市', '昭通市', '丽江市', '普洱市', '临沧市'],
        '贵州省': ['贵阳市', '六盘水市', '遵义市', '安顺市', '毕节市', '铜仁市'],
        '广西壮族自治区': ['南宁市', '柳州市', '桂林市', '梧州市', '北海市', '防城港市', '钦州市', '贵港市', '玉林市', '百色市', '贺州市', '河池市', '来宾市', '崇左市'],
        '内蒙古自治区': ['呼和浩特市', '包头市', '乌海市', '赤峰市', '通辽市', '鄂尔多斯市', '呼伦贝尔市', '巴彦淖尔市', '乌兰察布市'],
        '甘肃省': ['兰州市', '嘉峪关市', '金昌市', '白银市', '天水市', '武威市', '张掖市', '平凉市', '酒泉市', '庆阳市', '定西市', '陇南市'],
        '宁夏回族自治区': ['银川市', '石嘴山市', '吴忠市', '固原市', '中卫市'],
        '青海省': ['西宁市', '海东市'],
        '新疆维吾尔自治区': ['乌鲁木齐市', '克拉玛依市', '吐鲁番市', '哈密市'],
        '西藏自治区': ['拉萨市', '日喀则市', '昌都市', '林芝市', '山南市', '那曲市'],
        '海南省': ['海口市', '三亚市', '三沙市', '儋州市'],
        '台湾省': ['台北市', '高雄市', '新北市', '台中市', '台南市', '桃园市'],
        '香港特别行政区': ['香港'],
        '澳门特别行政区': ['澳门'],
    }

    city_regions_map = {
        '北京市': ['东城区','西城区','朝阳区','海淀区','丰台区','石景山区','通州区','昌平区','大兴区','顺义区','房山区','门头沟区','怀柔区','平谷区','密云区','延庆区'],
        '上海市': ['黄浦区','徐汇区','长宁区','静安区','普陀区','虹口区','杨浦区','闵行区','宝山区','嘉定区','浦东新区','金山区','松江区','青浦区','奉贤区','崇明区'],
        '广州市': ['越秀区','荔湾区','海珠区','天河区','白云区','黄埔区','番禺区','花都区','南沙区','增城区','从化区'],
        '深圳市': ['福田区','罗湖区','南山区','盐田区','宝安区','龙岗区','龙华区','坪山区','光明区'],
        '杭州市': ['上城区','拱墅区','西湖区','滨江区','萧山区','余杭区','临平区','钱塘区','富阳区','临安区'],
        '南京市': ['玄武区','秦淮区','鼓楼区','建邺区','栖霞区','雨花台区','江宁区','浦口区','六合区','溧水区','高淳区'],
        '苏州市': ['姑苏区','吴中区','相城区','虎丘区','吴江区','工业园区'],
        '青岛市': ['市南区','市北区','李沧区','崂山区','黄岛区','城阳区','即墨区','胶州市','平度市','莱西市'],
        '济南市': ['历下区','市中区','槐荫区','天桥区','历城区','长清区','章丘区','济阳区','莱芜区','钢城区'],
        '成都市': ['锦江区','青羊区','金牛区','武侯区','成华区','龙泉驿区','青白江区','新都区','温江区','双流区','郫都区','新津区'],
        '武汉市': ['江岸区','江汉区','硚口区','汉阳区','武昌区','青山区','洪山区','东西湖区','蔡甸区','江夏区','黄陂区','新洲区'],
        '重庆市': ['渝中区','江北区','南岸区','沙坪坝区','九龙坡区','巴南区','渝北区','北碚区','大渡口区','两江新区'],
        '西安市': ['新城区','碑林区','莲湖区','灞桥区','未央区','雁塔区','阎良区','临潼区','长安区','高新区'],
        '长沙市': ['芙蓉区','天心区','岳麓区','开福区','雨花区','望城区','长沙县','宁乡市','浏阳市'],
        '郑州市': ['中原区','二七区','管城回族区','金水区','上街区','惠济区','郑东新区','高新区'],
    }
    
    province = request.GET.get('province')
    city = request.GET.get('city')
    region = request.GET.get('region')
    price_min = request.GET.get('price_min')
    price_max = request.GET.get('price_max')
    
    if province and province in province_city_map:
        province_cities = province_city_map[province]
        houses = houses.filter(city__in=province_cities)

    valid_regions = None
    if city:
        houses = houses.filter(city=city)
        if city in city_regions_map:
            valid_regions = city_regions_map[city]
            houses = houses.filter(region__in=valid_regions)

    if region:
        houses = houses.filter(region=region)
    if price_min:
        houses = houses.filter(total_price__gte=price_min)
    if price_max:
        houses = houses.filter(total_price__lte=price_max)
        
    cities = []
    if province and province in province_city_map:
        cities = province_city_map[province]
    else:
        cities = sorted(set(House.objects.values_list('city', flat=True)))

    if valid_regions:
        regions = valid_regions
    elif city:
        regions = sorted(set(House.objects.filter(city=city).values_list('region', flat=True)))
    else:
        regions = sorted(set(House.objects.values_list('region', flat=True)))[:50]

    context = {
        'houses': houses[:100], 
        'provinces': list(province_city_map.keys()),
        'cities': cities,
        'regions': regions,
        'selected_province': province,
        'selected_city': city,
        'selected_region': region,
        'valid_regions': valid_regions or [],
        'selected_price_min': price_min,
        'selected_price_max': price_max,
        'province_city_json': json.dumps(province_city_map, ensure_ascii=False),
        'city_regions_json': json.dumps(city_regions_map, ensure_ascii=False),
    }
    return render(request, 'housing/list.html', context)

def predict_price(request):
    predicted_price = None
    prediction_details = None
    
    province_city_map = {
        '北京市': ['北京市'],
        '上海市': ['上海市'],
        '天津市': ['天津市'],
        '重庆市': ['重庆市'],
        '河北省': ['石家庄市', '唐山市', '秦皇岛市', '邯郸市', '邢台市', '保定市', '张家口市', '承德市', '沧州市', '廊坊市', '衡水市'],
        '山西省': ['太原市', '大同市', '阳泉市', '长治市', '晋城市', '朔州市', '晋中市', '运城市', '忻州市', '临汾市', '吕梁市'],
        '辽宁省': ['沈阳市', '大连市', '鞍山市', '抚顺市', '本溪市', '丹东市', '锦州市', '营口市', '阜新市', '辽阳市', '盘锦市', '铁岭市', '朝阳市', '葫芦岛市'],
        '吉林省': ['长春市', '吉林市', '四平市', '辽源市', '通化市', '白山市', '松原市', '白城市'],
        '黑龙江省': ['哈尔滨市', '齐齐哈尔市', '鸡西市', '鹤岗市', '双鸭山市', '大庆市', '伊春市', '佳木斯市', '七台河市', '牡丹江市', '黑河市', '绥化市'],
        '江苏省': ['南京市', '无锡市', '徐州市', '常州市', '苏州市', '南通市', '连云港市', '淮安市', '盐城市', '扬州市', '镇江市', '泰州市', '宿迁市'],
        '浙江省': ['杭州市', '宁波市', '温州市', '嘉兴市', '湖州市', '绍兴市', '金华市', '衢州市', '舟山市', '台州市', '丽水市'],
        '安徽省': ['合肥市', '芜湖市', '蚌埠市', '淮南市', '马鞍山市', '淮北市', '铜陵市', '安庆市', '黄山市', '滁州市', '阜阳市', '宿州市', '六安市', '亳州市', '池州市', '宣城市'],
        '福建省': ['福州市', '厦门市', '莆田市', '三明市', '泉州市', '漳州市', '南平市', '龙岩市', '宁德市'],
        '江西省': ['南昌市', '景德镇市', '萍乡市', '九江市', '新余市', '鹰潭市', '赣州市', '吉安市', '宜春市', '抚州市', '上饶市'],
        '山东省': ['济南市', '青岛市', '淄博市', '枣庄市', '东营市', '烟台市', '潍坊市', '济宁市', '泰安市', '威海市', '日照市', '临沂市', '德州市', '聊城市', '滨州市', '菏泽市'],
        '河南省': ['郑州市', '开封市', '洛阳市', '平顶山市', '安阳市', '鹤壁市', '新乡市', '焦作市', '濮阳市', '许昌市', '漯河市', '三门峡市', '南阳市', '商丘市', '信阳市', '周口市', '驻马店市'],
        '湖北省': ['武汉市', '黄石市', '十堰市', '宜昌市', '襄阳市', '鄂州市', '荆门市', '孝感市', '荆州市', '黄冈市', '咸宁市', '随州市'],
        '湖南省': ['长沙市', '株洲市', '湘潭市', '衡阳市', '邵阳市', '岳阳市', '常德市', '张家界市', '益阳市', '郴州市', '永州市', '怀化市', '娄底市'],
        '广东省': ['广州市', '韶关市', '深圳市', '珠海市', '汕头市', '佛山市', '江门市', '湛江市', '茂名市', '肇庆市', '惠州市', '梅州市', '汕尾市', '河源市', '阳江市', '清远市', '东莞市', '中山市', '潮州市', '揭阳市', '云浮市'],
        '广西壮族自治区': ['南宁市', '柳州市', '桂林市', '梧州市', '北海市', '防城港市', '钦州市', '贵港市', '玉林市', '百色市', '贺州市', '河池市', '来宾市', '崇左市'],
        '海南省': ['海口市', '三亚市', '三沙市', '儋州市'],
        '四川省': ['成都市', '自贡市', '攀枝花市', '泸州市', '德阳市', '绵阳市', '广元市', '遂宁市', '内江市', '乐山市', '南充市', '眉山市', '宜宾市', '广安市', '达州市', '雅安市', '巴中市', '资阳市'],
        '贵州省': ['贵阳市', '六盘水市', '遵义市', '安顺市', '毕节市', '铜仁市'],
        '云南省': ['昆明市', '曲靖市', '玉溪市', '保山市', '昭通市', '丽江市', '普洱市', '临沧市'],
        '西藏自治区': ['拉萨市', '日喀则市', '昌都市', '林芝市', '山南市', '那曲市'],
        '陕西省': ['西安市', '铜川市', '宝鸡市', '咸阳市', '渭南市', '延安市', '汉中市', '榆林市', '安康市', '商洛市'],
        '甘肃省': ['兰州市', '嘉峪关市', '金昌市', '白银市', '天水市', '武威市', '张掖市', '平凉市', '酒泉市', '庆阳市', '定西市', '陇南市'],
        '青海省': ['西宁市', '海东市'],
        '宁夏回族自治区': ['银川市', '石嘴山市', '吴忠市', '固原市', '中卫市'],
        '新疆维吾尔自治区': ['乌鲁木齐市', '克拉玛依市', '吐鲁番市', '哈密市'],
        '台湾省': ['台北市', '高雄市', '新北市', '台中市', '台南市', '桃园市'],
        '香港特别行政区': ['香港'],
        '澳门特别行政区': ['澳门'],
    }

    city_regions_map = {
        '北京市': ['东城区','西城区','朝阳区','海淀区','丰台区','石景山区','通州区','昌平区','大兴区','顺义区','房山区','门头沟区','怀柔区','平谷区','密云区','延庆区'],
        '上海市': ['黄浦区','徐汇区','长宁区','静安区','普陀区','虹口区','杨浦区','闵行区','宝山区','嘉定区','浦东新区','金山区','松江区','青浦区','奉贤区','崇明区'],
        '广州市': ['越秀区','荔湾区','海珠区','天河区','白云区','黄埔区','番禺区','花都区','南沙区','增城区','从化区'],
        '深圳市': ['福田区','罗湖区','南山区','盐田区','宝安区','龙岗区','龙华区','坪山区','光明区'],
        '杭州市': ['上城区','拱墅区','西湖区','滨江区','萧山区','余杭区','临平区','钱塘区','富阳区','临安区'],
        '南京市': ['玄武区','秦淮区','鼓楼区','建邺区','栖霞区','雨花台区','江宁区','浦口区','六合区','溧水区','高淳区'],
        '苏州市': ['姑苏区','吴中区','相城区','虎丘区','吴江区','工业园区'],
        '青岛市': ['市南区','市北区','李沧区','崂山区','黄岛区','城阳区','即墨区','胶州市','平度市','莱西市'],
        '济南市': ['历下区','市中区','槐荫区','天桥区','历城区','长清区','章丘区','济阳区','莱芜区','钢城区'],
        '成都市': ['锦江区','青羊区','金牛区','武侯区','成华区','龙泉驿区','青白江区','新都区','温江区','双流区','郫都区','新津区'],
        '武汉市': ['江岸区','江汉区','硚口区','汉阳区','武昌区','青山区','洪山区','东西湖区','蔡甸区','江夏区','黄陂区','新洲区'],
        '重庆市': ['渝中区','江北区','南岸区','沙坪坝区','九龙坡区','巴南区','渝北区','北碚区','大渡口区','两江新区'],
        '西安市': ['新城区','碑林区','莲湖区','灞桥区','未央区','雁塔区','阎良区','临潼区','长安区','高新区'],
        '长沙市': ['芙蓉区','天心区','岳麓区','开福区','雨花区','望城区','长沙县','宁乡市','浏阳市'],
        '郑州市': ['中原区','二七区','管城回族区','金水区','上街区','惠济区','郑东新区','高新区'],
    }

    if request.method == 'POST':
        province = request.POST.get('province')
        city = request.POST.get('city')
        region = request.POST.get('region')
        try:
            size = float(request.POST.get('size', 0))
            year = int(request.POST.get('year', 2000))
        except ValueError:
            size = 0
            year = 2000
        floor_type = request.POST.get('floor', '中楼层')
        
        if city and size > 0:
            base_qs = House.objects.filter(city=city)
            avg_unit = None

            if region and city in city_regions_map and region in city_regions_map[city]:
                region_qs = base_qs.filter(region=region)
                if region_qs.exists():
                    avg_unit = region_qs.aggregate(Avg('unit_price'))['unit_price__avg']

            if not avg_unit:
                avg_unit = base_qs.aggregate(Avg('unit_price'))['unit_price__avg']

            if not avg_unit and province in province_city_map:
                province_cities = province_city_map[province]
                province_qs = House.objects.filter(city__in=province_cities)
                avg_unit = province_qs.aggregate(Avg('unit_price'))['unit_price__avg']

            if not avg_unit:
                all_qs = House.objects.all()
                avg_unit = all_qs.aggregate(Avg('unit_price'))['unit_price__avg'] or 0
            
            year_factor = 1.0 + (year - 2010) * 0.005
            
            floor_factor = 1.0
            if '高' in floor_type:
                floor_factor = 1.02
            elif '中' in floor_type:
                floor_factor = 1.05
            elif '低' in floor_type:
                floor_factor = 0.95
                
            estimated_total = float(avg_unit) * size * year_factor * floor_factor / 10000.0
            
            predicted_price = round(estimated_total, 2)
            prediction_details = {
                'base_unit_price': round(avg_unit, 2),
                'size': size,
                'year_factor': round(year_factor, 3),
                'floor_factor': floor_factor,
                'province': province,
                'city': city,
                'region': region,
            }

    context = {
        'predicted_price': predicted_price,
        'details': prediction_details,
        'provinces': list(province_city_map.keys()),
        'province_city_json': json.dumps(province_city_map, ensure_ascii=False),
        'city_regions_json': json.dumps(city_regions_map, ensure_ascii=False),
    }
    return render(request, 'housing/predict.html', context)

def house_detail(request, pk):
    house = get_object_or_404(House, pk=pk)
    return render(request, 'housing/detail.html', {'house': house})

def analysis(request):
    """
    Analysis View (Chinese)
    """
    # 1. Handle Dynamic Sidebar based on Province
    province_param = request.GET.get('province', '山东省')
    
    # Define Province -> City mapping (manual or derived from DB)
    # Since DB has random cities, let's query what we have
    # If we had a Province field, this would be easier. 
    # For now, we'll use a hardcoded mapping that matches our data generator.
    province_city_map = {
        '山东省': ['青岛市', '济南市', '烟台市', '潍坊市', '淄博市', '临沂市', '济宁市', '泰安市', '威海市', '日照市', '东营市', '滨州市', '德州市', '聊城市', '菏泽市', '枣庄市'],
        '河北省': ['石家庄市', '唐山市', '秦皇岛市', '邯郸市', '邢台市', '保定市', '张家口市', '承德市', '沧州市', '廊坊市', '衡水市'],
        '广东省': ['广州市', '深圳市', '珠海市', '汕头市', '佛山市', '韶关市', '湛江市', '肇庆市', '江门市', '茂名市', '惠州市', '梅州市', '汕尾市', '河源市', '阳江市', '清远市', '东莞市', '中山市', '潮州市', '揭阳市', '云浮市'],
        '江苏省': ['南京市', '无锡市', '徐州市', '常州市', '苏州市', '南通市', '连云港市', '淮安市', '盐城市', '扬州市', '镇江市', '泰州市', '宿迁市'],
        '浙江省': ['杭州市', '宁波市', '温州市', '嘉兴市', '湖州市', '绍兴市', '金华市', '衢州市', '舟山市', '台州市', '丽水市'],
        '北京市': ['北京市'],
        '上海市': ['上海市'],
        '天津市': ['天津市'],
        '重庆市': ['重庆市'],
        '河南省': ['郑州市', '开封市', '洛阳市', '平顶山市', '安阳市', '鹤壁市', '新乡市', '焦作市', '濮阳市', '许昌市', '漯河市', '三门峡市', '南阳市', '商丘市', '信阳市', '周口市', '驻马店市'],
        '湖北省': ['武汉市', '黄石市', '十堰市', '宜昌市', '襄阳市', '鄂州市', '荆门市', '孝感市', '荆州市', '黄冈市', '咸宁市', '随州市'],
        '湖南省': ['长沙市', '株洲市', '湘潭市', '衡阳市', '邵阳市', '岳阳市', '常德市', '张家界市', '益阳市', '郴州市', '永州市', '怀化市', '娄底市'],
        '四川省': ['成都市', '自贡市', '攀枝花市', '泸州市', '德阳市', '绵阳市', '广元市', '遂宁市', '内江市', '乐山市', '南充市', '眉山市', '宜宾市', '广安市', '达州市', '雅安市', '巴中市', '资阳市'],
        '福建省': ['福州市', '厦门市', '莆田市', '三明市', '泉州市', '漳州市', '南平市', '龙岩市', '宁德市'],
        '安徽省': ['合肥市', '芜湖市', '蚌埠市', '淮南市', '马鞍山市', '淮北市', '铜陵市', '安庆市', '黄山市', '滁州市', '阜阳市', '宿州市', '六安市', '亳州市', '池州市', '宣城市'],
        '江西省': ['南昌市', '景德镇市', '萍乡市', '九江市', '新余市', '鹰潭市', '赣州市', '吉安市', '宜春市', '抚州市', '上饶市'],
        '辽宁省': ['沈阳市', '大连市', '鞍山市', '抚顺市', '本溪市', '丹东市', '锦州市', '营口市', '阜新市', '辽阳市', '盘锦市', '铁岭市', '朝阳市', '葫芦岛市'],
        '黑龙江省': ['哈尔滨市', '齐齐哈尔市', '鸡西市', '鹤岗市', '双鸭山市', '大庆市', '伊春市', '佳木斯市', '七台河市', '牡丹江市', '黑河市', '绥化市'],
        '吉林省': ['长春市', '吉林市', '四平市', '辽源市', '通化市', '白山市', '松原市', '白城市'],
        '陕西省': ['西安市', '铜川市', '宝鸡市', '咸阳市', '渭南市', '延安市', '汉中市', '榆林市', '安康市', '商洛市'],
        '山西省': ['太原市', '大同市', '阳泉市', '长治市', '晋城市', '朔州市', '晋中市', '运城市', '忻州市', '临汾市', '吕梁市'],
        '云南省': ['昆明市', '曲靖市', '玉溪市', '保山市', '昭通市', '丽江市', '普洱市', '临沧市'],
        '贵州省': ['贵阳市', '六盘水市', '遵义市', '安顺市', '毕节市', '铜仁市'],
        '广西壮族自治区': ['南宁市', '柳州市', '桂林市', '梧州市', '北海市', '防城港市', '钦州市', '贵港市', '玉林市', '百色市', '贺州市', '河池市', '来宾市', '崇左市'],
        '内蒙古自治区': ['呼和浩特市', '包头市', '乌海市', '赤峰市', '通辽市', '鄂尔多斯市', '呼伦贝尔市', '巴彦淖尔市', '乌兰察布市'],
        '甘肃省': ['兰州市', '嘉峪关市', '金昌市', '白银市', '天水市', '武威市', '张掖市', '平凉市', '酒泉市', '庆阳市', '定西市', '陇南市'],
        '宁夏回族自治区': ['银川市', '石嘴山市', '吴忠市', '固原市', '中卫市'],
        '青海省': ['西宁市', '海东市'],
        '新疆维吾尔自治区': ['乌鲁木齐市', '克拉玛依市', '吐鲁番市', '哈密市'],
        '西藏自治区': ['拉萨市', '日喀则市', '昌都市', '林芝市', '山南市', '那曲市'],
        '海南省': ['海口市', '三亚市', '三沙市', '儋州市'],
        '台湾省': ['台北市', '高雄市', '新北市', '台中市', '台南市', '桃园市'],
        '香港特别行政区': ['香港'],
        '澳门特别行政区': ['澳门']
    }
    
    # Get cities for selected province
    # Filter only cities that actually exist in DB to avoid empty clicks
    available_cities = set(House.objects.values_list('city', flat=True).distinct())
    
    # Determine which provinces have data
    available_provinces = []
    for province, cities in province_city_map.items():
        # Check if any city in this province has data
        if any(city in available_cities for city in cities):
            available_provinces.append(province)
    
    # If province_param is not in available, fallback
    if province_param not in available_provinces and available_provinces:
        province_param = available_provinces[0]

    # Get cities for the current province (for data filtering)
    current_province_cities = province_city_map.get(province_param, [])
    
    # Filter houses by current province cities
    province_houses = House.objects.all()
    if current_province_cities:
        province_houses = province_houses.filter(city__in=current_province_cities)
        
    # --- Prepare Data for Charts ---
    
    # 1. Map Data (Scatter) - Already have filtered query `province_houses`
    # We need to limit the number of points for performance if there are too many
    # Note: House model does not have longitude/latitude, so we remove them to avoid FieldError
    # Convert Decimals to floats to avoid JS ReferenceError: Decimal is not defined
    raw_scatter = list(province_houses.values('city', 'region', 'total_price', 'unit_price')[:2000])
    scatter_data = [
        {
            'city': item['city'],
            'region': item['region'],
            'total_price': float(item['total_price']),
            'unit_price': float(item['unit_price'])
        }
        for item in raw_scatter
    ]

    # 2. City Price Bar Chart (Dynamic for selected province)
    # Calculate average unit price per city in this province
    city_price_stats = province_houses.values('city').annotate(
        avg_price=Avg('unit_price')
    ).order_by('avg_price')
    
    city_avg_prices = {
        'cities': [item['city'] for item in city_price_stats],
        'prices': [float(round(item['avg_price'], 2)) for item in city_price_stats]
    }

    # 3. Trend Line Chart (Dynamic for selected province)
    # Count listings created per year (or month if you prefer, sticking to year for simplicity/volume)
    trend_stats = province_houses.annotate(
        year=TruncYear('created_at')
    ).values('year').annotate(
        count=Count('id')
    ).order_by('year')
    
    trend_data = {
        'years': [item['year'].strftime('%Y') if item['year'] else 'Unknown' for item in trend_stats],
        'counts': [item['count'] for item in trend_stats]
    }

    context = {
        'scatter_data': json.dumps(scatter_data),
        'current_province': province_param,
        'provinces': available_provinces,
        'city_avg_prices': json.dumps(city_avg_prices),
        'trend_data': json.dumps(trend_data),
    }

    return render(request, 'housing/analysis.html', context)
