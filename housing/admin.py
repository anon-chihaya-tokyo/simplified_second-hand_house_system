from django.contrib import admin
from .models import House

@admin.register(House)
class HouseAdmin(admin.ModelAdmin):
    list_display = ('title', 'city', 'region', 'community', 'total_price', 'unit_price', 'size', 'created_at')
    list_filter = ('city', 'region', 'layout', 'direction')
    search_fields = ('title', 'community', 'region')
    ordering = ('-created_at',)
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'url')
        }),
        ('Location', {
            'fields': ('city', 'region', 'neighborhood', 'community')
        }),
        ('Pricing & Size', {
            'fields': ('total_price', 'unit_price', 'size', 'layout')
        }),
        ('Details', {
            'fields': ('direction', 'floor', 'year_built', 'created_at')
        }),
    )
