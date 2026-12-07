from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify


class Organization(models.Model):
    """A company / institution that posts jobs or is listed in the directory."""
    
    INDUSTRY_CHOICES = [
        ('Manufacturing', 'Manufacturing'),
        ('Technology & IT', 'Technology & IT'),
        ('Telecommunications', 'Telecommunications'),
        ('Banking & Finance', 'Banking & Finance'),
        ('Insurance', 'Insurance'),
        ('Education & Universities', 'Education & Universities'),
        ('Healthcare & Hospitals', 'Healthcare & Hospitals'),
        ('Pharmaceuticals', 'Pharmaceuticals'),
        ('NGO & Non-Profit', 'NGO & Non-Profit'),
        ('Government & Public Sector', 'Government & Public Sector'),
        ('Retail & E-commerce', 'Retail & E-commerce'),
        ('Supermarkets & Grocery', 'Supermarkets & Grocery'), # NEW
        ('Hospitality & Tourism', 'Hospitality & Tourism'),
        ('Construction & Real Estate', 'Construction & Real Estate'),
        ('Agriculture & Agribusiness', 'Agriculture & Agribusiness'),
        ('Automotive & Transport', 'Automotive & Transport'),
        ('Vehicle Tracking & Security', 'Vehicle Tracking & Security'), # NEW
        ('Logistics & Supply Chain', 'Logistics & Supply Chain'),
        ('Legal & Professional Services', 'Legal & Professional Services'),
        ('Energy & Utilities', 'Energy & Utilities'),
        ('Media & Entertainment', 'Media & Entertainment'),
        ('Security Services', 'Security Services'),
        ('Mining & Natural Resources', 'Mining & Natural Resources'),
        ('Other', 'Other'),
    ]

    name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    industry = models.CharField(max_length=100, choices=INDUSTRY_CHOICES, default='Other')
    
    description = models.TextField(blank=True, help_text="Long description of the company, what they do, and their history.")
    brief_description = models.CharField(max_length=250, blank=True, help_text="A short 1-2 sentence summary for the directory cards.")
    
    website = models.URLField(blank=True)
    logo = models.ImageField(upload_to='org_logos/', blank=True, null=True)
    
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    
    # Location & Map Fields
    physical_address = models.CharField(max_length=255, blank=True, help_text="e.g., Upper Hill, Nairobi")
    location = models.CharField(max_length=120, blank=True, default="Nairobi, Kenya")
    map_link = models.URLField(max_length=500, blank=True, help_text="Paste the Google Maps link here")
    
    year_established = models.PositiveIntegerField(null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    is_claimed = models.BooleanField(default=False, help_text="Has the business claimed this profile?")
    is_hiring = models.BooleanField(default=True, help_text="Are they currently posting jobs on Weraiko?")
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Organization'
        verbose_name_plural = 'Organizations'

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            n = 1
            while Organization.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                n += 1
                slug = f'{base}-{n}'
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class AdminProfile(models.Model):
    """Links a Django User to a role + (optionally) an Organization."""
    ROLE_SUPER = 'SUPER_ADMIN'
    ROLE_ORG = 'ORG_ADMIN'
    ROLE_SUB = 'SUB_ADMIN'
    ROLE_CHOICES = [
        (ROLE_SUPER, 'Super Admin'),
        (ROLE_ORG, 'Organization Admin'),
        (ROLE_SUB, 'Sub Admin'),
    ]

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='admin_profile'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_ORG)
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE,
        null=True, blank=True, related_name='admins',
        help_text='Leave blank for Super Admin.'
    )
    phone = models.CharField(max_length=30, blank=True)
    must_change_password = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['user__username']
        verbose_name = 'Admin Profile'
        verbose_name_plural = 'Admin Profiles'

    def __str__(self):
        org = self.organization.name if self.organization else '—'
        return f'{self.user.username} ({self.get_role_display()}) @ {org}'

    @property
    def is_super_admin(self):
        return self.role == self.ROLE_SUPER
