from django.contrib import admin
from .models import Job, Application, Guide


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'company', 'category', 'secondary_category', 'job_type',
        'education_level', 'location',
        'posted_date', 'expires_at', 'is_active'
    )
    list_filter = (
        'category', 'secondary_category', 'job_type', 'education_level',
        'application_type', 'is_active', 'organization'
    )
    search_fields = ('title', 'company', 'location')
    date_hierarchy = 'posted_date'
    readonly_fields = ('posted_date', 'expires_at')
    fieldsets = (
        ('Core', {
            'fields': (
                'title', 'category', 'secondary_category',
                'company', 'organization',
                'location', 'source',
            )
        }),
        ('Summary', {
            'fields': ('description',),
            'description': 'Short 1–2 line summary shown on the jobs list page.'
        }),
        ('Full description', {
            'fields': ('full_description',),
            'description': (
                'The full job text shown on the detail page. '
                'Use ## for headings. Separate paragraphs with blank lines.'
            )
        }),
        ('Lists', {
            'fields': ('responsibilities', 'qualifications'),
            'description': 'JSON arrays. Example: ["Item 1", "Item 2"]'
        }),
        ('Metadata', {
            'fields': ('job_type', 'education_level', 'salary_range', 'deadline')
        }),
        ('Application', {
            'fields': ('application_type', 'application_target', 'application_custom_text')
        }),
        ('Lifecycle', {
            'fields': ('is_active', 'posted_date', 'expires_at', 'posted_by_email')
        }),
    )


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'job', 'submitted_at')
    list_filter = ('submitted_at', 'job')
    search_fields = ('name', 'email', 'job__title')
    readonly_fields = ('submitted_at',)


@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'author', 'read_minutes', 'is_published', 'published_at')
    list_filter = ('category', 'is_published', 'author')
    search_fields = ('title', 'excerpt', 'content')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('published_at', 'updated_at')
    fieldsets = (
        ('Basics', {
            'fields': ('title', 'slug', 'category', 'author', 'read_minutes', 'is_published')
        }),
        ('Content', {
            'fields': ('excerpt','cover_image', 'content')
        }),
        ('Timestamps', {
            'fields': ('published_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
from .models import Job, Company # Import Company

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'website')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    # This allows you to see the logo in the admin list
    readonly_fields = ('logo_preview',)

    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'slug', 'website')
        }),
        ('SEO & Description', {
            'fields': ('description',)
        }),
        ('Branding', {
            'fields': ('logo', 'logo_preview'),
            'description': 'Upload a company logo. (Cropping is handled on the frontend).'
        }),
    )

def logo_preview(self, obj):
        if obj.logo:
            return f'<img src="{obj.logo.url}" style="max-height: 100px; border-radius: 8px;" />'
        return "No logo uploaded"
    logo_preview.allow_tags = True
    logo_preview.short_description = "Current Logo"

# Keep your existing JobAdmin
@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    # ... your existing JobAdmin code ...
    pass