from django.contrib import admin
from .models import (ThemeSettings, MenuItem, Page, Block, Product, News,
                     Agency, Testimonial, FAQ, Partner, ContactMessage, SiteStat)

admin.site.register(ThemeSettings)
admin.site.register(MenuItem, list_display=('label', 'url', 'order', 'is_active'))
admin.site.register(SiteStat, list_display=('label', 'value', 'order', 'is_active'))


class BlockInline(admin.StackedInline):
    model = Block
    extra = 0
    fieldsets = (
        ('Contenu', {'fields': ('block_type', 'title', 'subtitle', 'content',
                                'background_image', 'background_video',
                                'background_color', 'text_color')}),
        ('Animation', {'fields': ('animation_type', 'animation_direction',
                                  'animation_duration_ms', 'animation_delay_ms')}),
        ('Visibilite', {'fields': ('order', 'is_active')}),
    )


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'is_active', 'updated_at')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [BlockInline]
    fieldsets = (
        ('Page', {'fields': ('title', 'slug', 'is_active', 'requires_auth')}),
        ('SEO', {'fields': ('seo_title', 'seo_description', 'seo_keywords', 'og_image')}),
    )


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'interest_rate', 'is_active')
    list_filter = ('category', 'is_active')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'published_at', 'is_published')
    prepopulated_fields = {'slug': ('title',)}


admin.site.register(Agency, list_display=('name', 'city', 'phone', 'is_active'))
admin.site.register(Testimonial, list_display=('member_name', 'rating', 'is_active'))
admin.site.register(FAQ, list_display=('question', 'category', 'order', 'is_active'))
admin.site.register(Partner, list_display=('name', 'order', 'is_active'))
admin.site.register(ContactMessage, list_display=('name', 'email', 'subject', 'created_at', 'is_handled'),
                    list_filter=('is_handled',))
