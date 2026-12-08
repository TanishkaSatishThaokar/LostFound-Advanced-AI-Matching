from django.contrib import admin
from .models import Item, Profile

admin.site.site_header = 'Lost & Found Admin'
admin.site.site_title = 'Lost & Found Admin'
admin.site.index_title = 'Advanced data tools'


@admin.action(description='Mark selected as resolved')
def mark_resolved(modeladmin, request, queryset):
    queryset.update(status='resolved')


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'item_type', 'category', 'location',
        'status', 'reported_by', 'created_at'
    )
    list_filter = ('item_type', 'status', 'category', 'location')
    search_fields = ('title', 'description')
    actions = [mark_resolved]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'usn')