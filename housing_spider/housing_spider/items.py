import scrapy

class HousingSpiderItem(scrapy.Item):
    title = scrapy.Field()
    city = scrapy.Field()
    region = scrapy.Field()
    neighborhood = scrapy.Field()
    community = scrapy.Field()
    total_price = scrapy.Field()
    unit_price = scrapy.Field()
    layout = scrapy.Field()
    size = scrapy.Field()
    direction = scrapy.Field()
    floor = scrapy.Field()
    year_built = scrapy.Field()
    url = scrapy.Field()
