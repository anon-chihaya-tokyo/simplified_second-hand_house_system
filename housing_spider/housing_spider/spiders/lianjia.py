import re
import scrapy
from urllib.parse import urlparse
from housing_spider.items import HousingSpiderItem

class LianjiaSpider(scrapy.Spider):
    name = "lianjia"
    allowed_domains = ["lianjia.com"]
    # Example districts for Qingdao; can add more city codes if needed
    start_urls = [
        "https://qd.lianjia.com/ershoufang/licang/",
        "https://qd.lianjia.com/ershoufang/shibei/",
        "https://qd.lianjia.com/ershoufang/shinan/",
        "https://qd.lianjia.com/ershoufang/laoshan/",
        # Add more cities
        "https://bj.lianjia.com/ershoufang/chaoyang/",
        "https://bj.lianjia.com/ershoufang/haidian/",
        "https://sh.lianjia.com/ershoufang/pudong/",
        "https://sh.lianjia.com/ershoufang/xuhui/",
        "https://gz.lianjia.com/ershoufang/tianhe/",
        "https://gz.lianjia.com/ershoufang/yuexiu/",
        "https://sz.lianjia.com/ershoufang/nanshan/",
        "https://sz.lianjia.com/ershoufang/futian/",
        "https://cd.lianjia.com/ershoufang/jinjiang/",
        "https://cd.lianjia.com/ershoufang/gaoxin7/",
    ]

    city_code_map = {
        "bj": "北京市",
        "sh": "上海市",
        "gz": "广州市",
        "sz": "深圳市",
        "qd": "青岛市",
        "jn": "济南市",
        "yt": "烟台市",
        "wf": "潍坊市",
        "xa": "西安市",
        "cd": "成都市",
        "wh": "武汉市",
        "cq": "重庆市",
    }

    qd_region_map = {
        "licang": "李沧区",
        "shibei": "市北区",
        "shinan": "市南区",
        "laoshan": "崂山区",
        "chengyang": "城阳区",
        "huangdao": "黄岛区",
        "jimo": "即墨区",
    }

    def parse(self, response):
        hostname = urlparse(response.url).hostname or ""
        city_code = hostname.split(".")[0] if "." in hostname else ""
        city_name = self.city_code_map.get(city_code, city_code)

        # Region from path segment after ershoufang/
        region_slug = ""
        m = re.search(r"/ershoufang/([^/]+)/?", response.url)
        if m:
            region_slug = m.group(1).lower()
        region_name = self.qd_region_map.get(region_slug, None)

        for house in response.css("ul.sellListContent li"):
            item = HousingSpiderItem()
            item["city"] = city_name
            item["region"] = region_name

            item["title"] = house.css("div.title a::text").get()
            item["url"] = house.css("div.title a::attr(href)").get()

            # Community and region from positionInfo
            pos_links = house.css("div.positionInfo a::text").getall()
            if pos_links:
                # First link is community name; second usually district/area
                item["community"] = pos_links[0].strip()
                if not item["region"] and len(pos_links) > 1:
                    item["region"] = pos_links[1].strip()
            else:
                # Fallback: parse text and split
                pos_text = "".join(house.css("div.positionInfo::text").getall()).strip()
                if pos_text:
                    parts = re.split(r"[|·\- ]+", pos_text)
                    if parts:
                        item["community"] = parts[0].strip()

            # House info string: layout | size | direction ...
            info_text = house.css("div.houseInfo::text").get()
            if info_text:
                parts = [p.strip() for p in info_text.split("|")]
                if len(parts) > 0:
                    item["layout"] = parts[0]
                if len(parts) > 1:
                    size_match = re.search(r"([\d\.]+)", parts[1])
                    item["size"] = float(size_match.group(1)) if size_match else 0
                if len(parts) > 2:
                    item["direction"] = parts[2]
                
                # Parse floor and year_built from remaining parts
                for p in parts[3:]:
                    if "层" in p:
                        item["floor"] = p
                    elif "年建" in p:
                        item["year_built"] = p.replace("年建", "").strip()

            # Prices
            tp = house.css("div.totalPrice span::text").get()
            item["total_price"] = float(tp) if tp and tp.replace(".", "").isdigit() else 0

            up_text = house.css("div.unitPrice span::text").get() or house.css("div.unitPrice::attr(data-price)").get()
            if up_text:
                # up_text like "单价12345元/平"
                up_match = re.search(r"([\d\.]+)", up_text)
                item["unit_price"] = float(up_match.group(1)) if up_match else 0
            else:
                item["unit_price"] = 0

            yield item

        # Pagination: try rel=next or text contains 下一页
        next_href = response.css('a[rel="next"]::attr(href)').get()
        if not next_href:
            next_href = response.xpath('//a[contains(text(),"下一页")]/@href').get()
        if next_href:
            yield response.follow(next_href, callback=self.parse)
