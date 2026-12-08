from datetime import timedelta, date
from django.core.paginator import Paginator
from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import render, get_object_or_404
from django.http import Http404
from django.db.models import Q
from django.utils.text import slugify
import html as html_module
import re
from accounts.models import Organization
from django.db.models import Count, Q
from .models import Route


from .models import Job, Application, Guide
from .serializers import (
    JobSerializer, ApplicationSerializer,
    GuideListSerializer, GuideDetailSerializer,
)
JOBS_PER_PAGE = 40


# ============================================================
# Public API
# ============================================================

def active_jobs_qs():
    """All jobs that should be publicly visible right now."""
    return (
        Job.objects
        .filter(is_active=True, expires_at__gt=timezone.now())
        .order_by('-posted_date')
    )


@api_view(['GET'])
def job_list(request):
    """GET /api/jobs/ — public list of active jobs."""
    jobs = active_jobs_qs()
    serializer = JobSerializer(jobs, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def job_detail(request, pk):
    """GET /api/jobs/<id>/ — public single job."""
    try:
        job = active_jobs_qs().get(pk=pk)
    except Job.DoesNotExist:
        return Response({'detail': 'Job not found or expired.'},
                        status=status.HTTP_404_NOT_FOUND)
    return Response(JobSerializer(job).data)


@api_view(['POST'])
def job_apply(request, pk):
    """POST /api/jobs/<id>/apply/ — submit an application."""
    try:
        job = active_jobs_qs().get(pk=pk)
    except Job.DoesNotExist:
        return Response({'detail': 'Job not found or expired.'},
                        status=status.HTTP_404_NOT_FOUND)

    serializer = ApplicationSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(job=job)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def guide_list(request):
    """GET /api/guides/ — public list of published guides."""
    guides = Guide.objects.filter(is_published=True).order_by('-published_at')
    serializer = GuideListSerializer(guides, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
def guide_detail(request, slug):
    """GET /api/guides/<slug>/ — full guide."""
    try:
        guide = Guide.objects.get(slug=slug, is_published=True)
    except Guide.DoesNotExist:
        return Response({'detail': 'Guide not found.'},
                        status=status.HTTP_404_NOT_FOUND)
    serializer = GuideDetailSerializer(guide, context={'request': request})
    return Response(serializer.data)


# ============================================================
# Helpers — full description + custom text link extraction
# ============================================================

def _render_full_description(text):
    """Convert plain text with ## headings into safe HTML."""
    if not text:
        return ''
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    blocks = [b.strip() for b in text.split('\n\n') if b.strip()]
    parts = []
    for block in blocks:
        if block.startswith('### '):
            parts.append(f'<h3>{html_module.escape(block[4:].strip())}</h3>')
        elif block.startswith('## '):
            parts.append(f'<h2>{html_module.escape(block[3:].strip())}</h2>')
        elif block.startswith('# '):
            parts.append(f'<h2>{html_module.escape(block[2:].strip())}</h2>')
        else:
            parts.append(f'<p>{html_module.escape(block)}</p>')
    return ''.join(parts)


def _extract_link(text):
    """Extract the first email or URL from custom text.
    Returns (kind, value) where kind is 'email' | 'link' | None."""
    if not text:
        return (None, None)

    email_match = re.search(
        r'\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b',
        text,
    )
    if email_match:
        return ('email', email_match.group(1))

    url_match = re.search(
        r'((?:https?://|www\.)[^\s<>"\']+)',
        text,
    )
    if url_match:
        url = url_match.group(1).rstrip('.,;:)!?')
        if not url.startswith('http'):
            url = 'https://' + url
        return ('link', url)

    return (None, None)


# ============================================================
# Server-rendered job detail page (SSR)
# ============================================================

def job_page(request, slug):
    """Server-rendered job detail page — fully crawlable by Google / AI."""
    job = get_object_or_404(Job, slug=slug)

    # Related jobs — same category, still active
    related = (
        Job.objects
        .filter(is_active=True, expires_at__gt=timezone.now(), category=job.category)
        .exclude(pk=job.pk)
        .order_by('-posted_date')[:3]
    )
    # Fallback: if no matches in same category, show latest active jobs
    if not related:
        related = (
            Job.objects
            .filter(is_active=True, expires_at__gt=timezone.now())
            .exclude(pk=job.pk)
            .order_by('-posted_date')[:3]
        )

    auto_kind, auto_target = (None, None)
    if job.application_type == 'CUSTOM' and job.application_custom_text:
        auto_kind, auto_target = _extract_link(job.application_custom_text)

    return render(request, 'jobs/job_page.html', {
        'job': job,
        'full_description_html': _render_full_description(job.full_description),
        'related_jobs': related,
        'auto_apply_kind': auto_kind,
        'auto_apply_target': auto_target,
        'today': date.today(),
    })


# ============================================================
# SEO Landing Pages — Education + Category
# ============================================================

EDUCATION_SLUGS = {
    'certificate-jobs-in-kenya':  ('CERTIFICATE', 'Certificate Jobs in Kenya'),
    'diploma-jobs-in-kenya':      ('DIPLOMA',     'Diploma Jobs in Kenya'),
    'degree-jobs-in-kenya':       ('BACHELOR',    'Degree Jobs in Kenya'),
    'masters-jobs-in-kenya':      ('MASTERS',     "Master's Jobs in Kenya"),
    'form-four-leavers-jobs':     ('__BLANK__', 'Form Four Leaver Jobs in Kenya'),
}

CATEGORY_SLUGS = {
    'ict-jobs-in-kenya':              ('Technology & IT',           'ICT & IT Jobs in Kenya'),
    'engineering-jobs-in-kenya':      ('Engineering',               'Engineering Jobs in Kenya'),
    'customer-service-jobs-in-kenya': ('Customer Service',          'Customer Service Jobs in Kenya'),
    'business-jobs-in-kenya':         ('Business & Administration', 'Business & Admin Jobs in Kenya'),
    'hr-jobs-in-kenya':               ('Human Resources (HR)',      'Human Resources (HR) Jobs in Kenya'),
    'finance-jobs-in-kenya':          ('Finance & Accounting',      'Finance & Accounting Jobs in Kenya'),
    'hospitality-jobs-in-kenya':      ('Hospitality & Tourism',     'Hospitality & Tourism Jobs in Kenya'),
    'hospital-jobs-in-kenya':         ('Health & Medicine',         'Health & Medical Jobs in Kenya'),
    'teaching-jobs-in-kenya':         ('Education & Teaching',      'Teaching Jobs in Kenya'),
    'sales-jobs-in-kenya':            ('Sales & Marketing',         'Sales & Marketing Jobs in Kenya'),
    'transport-jobs-in-kenya':        ('Transport & Logistics',     'Transport & Logistics Jobs in Kenya'),
    'security-jobs-in-kenya':         ('Security & Safety',         'Security & Safety Jobs in Kenya'),

    
}


def _seo_jobs_qs(**filters):
    """Active jobs filtered by given fields, newest first."""
    return (
        Job.objects
        .filter(is_active=True, expires_at__gt=timezone.now(), **filters)
        .order_by('-posted_date')
    )


def education_jobs(request, slug):
    """SEO landing page: /jobs/education/<slug>/."""
    if slug not in EDUCATION_SLUGS:
        raise Http404('Unknown education slug')
    level, heading = EDUCATION_SLUGS[slug]

    if level == '__BLANK__':
        jobs_qs = (
            Job.objects
            .filter(is_active=True, expires_at__gt=timezone.now())
            .filter(Q(education_level='') | Q(education_level__isnull=True))
            .order_by('-posted_date')
        )
    else:
        jobs_qs = _seo_jobs_qs(education_level=level)

    total_count = jobs_qs.count()
    paginator = Paginator(jobs_qs, JOBS_PER_PAGE)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    return render(request, 'jobs/seo_landing.html', {
        'jobs': page_obj,
        'page_obj': page_obj,
        'paginator': paginator,
        'total_count': total_count,
        'heading': heading,
        'intro': (
            f'Find {heading.lower()} and explore {total_count} current job vacancies in Kenya. '
'Review the qualifications and application requirements for each position.'
        ),
        'canonical_url': f'https://wera-iko.co.ke/jobs/education/{slug}/',
        'page_kind': 'education',
    })

def category_jobs(request, slug):
    """SEO landing page: /jobs/category/<slug>/."""
    from django.db.models import Q
    if slug not in CATEGORY_SLUGS:
        raise Http404('Unknown category slug')
    category, heading = CATEGORY_SLUGS[slug]

    jobs_qs = (
        Job.objects
        .filter(is_active=True, expires_at__gt=timezone.now())
        .filter(Q(category=category) | Q(secondary_category=category))
        .order_by('-posted_date')
    )

    total_count = jobs_qs.count()
    paginator = Paginator(jobs_qs, JOBS_PER_PAGE)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    return render(request, 'jobs/seo_landing.html', {
        'jobs': page_obj,                    # paginated object
        'page_obj': page_obj,
        'paginator': paginator,
        'total_count': total_count,
        'heading': heading,
        'intro': (
           f'Explore {total_count} current {heading.lower()} in Kenya. '
'Find job vacancies, review the requirements and learn how to apply.'
        ),
        'canonical_url': f'https://wera-iko.co.ke/jobs/category/{slug}/',
        'page_kind': 'category',
    })


# ============================================================
# Location Landing Pages
# ============================================================

LOCATION_SLUGS = {
    'nairobi-jobs':      ('Nairobi, Kenya',   'Jobs in Nairobi'),
    'mombasa-jobs':      ('Mombasa, Kenya',   'Jobs in Mombasa'),
    'kisumu-jobs':       ('Kisumu, Kenya',    'Jobs in Kisumu'),
    'nakuru-jobs':       ('Nakuru, Kenya',    'Jobs in Nakuru'),
    'eldoret-jobs':      ('Eldoret, Kenya',   'Jobs in Eldoret'),
    'thika-jobs':        ('Thika, Kenya',     'Jobs in Thika'),
    'kajiado-jobs':      ('Kajiado, Kenya',   'Jobs in Kajiado'),
    'machakos-jobs':     ('Machakos, Kenya',  'Jobs in Machakos'),
    'meru-jobs':         ('Meru, Kenya',      'Jobs in Meru'),
    'kisii-jobs':        ('Kisii, Kenya',     'Jobs in Kisii'),
    'kericho-jobs':      ('Kericho, Kenya',   'Jobs in Kericho'),
    'nyeri-jobs':        ('Nyeri, Kenya',     'Jobs in Nyeri'),
    'embu-jobs':         ('Embu, Kenya',      'Jobs in Embu'),
    'kitui-jobs':        ('Kitui, Kenya',     'Jobs in Kitui'),
    'kwale-jobs':             ('Kwale, Kenya', 'Jobs in Kwale'),
    'kilifi-jobs':             ('Kilifi, Kenya', 'Jobs in Kilifi'),
    'tana-river-jobs':         ('Tana River, Kenya', 'Jobs in Tana River'),
    'lamu-jobs':               ('Lamu, Kenya', 'Jobs in Lamu'),
    'taita-taveta-jobs':       ('Taita Taveta, Kenya', 'Jobs in Taita Taveta'),
    'garissa-jobs':            ('Garissa, Kenya', 'Jobs in Garissa'),
    'wajir-jobs':              ('Wajir, Kenya', 'Jobs in Wajir'),
    'mandera-jobs':            ('Mandera, Kenya', 'Jobs in Mandera'),
   'marsabit-jobs':           ('Marsabit, Kenya', 'Jobs in Marsabit'),
   'isiolo-jobs':             ('Isiolo, Kenya', 'Jobs in Isiolo'),
   'tharaka-nithi-jobs':      ('Tharaka Nithi, Kenya', 'Jobs in Tharaka Nithi'),
   'makueni-jobs':            ('Makueni, Kenya', 'Jobs in Makueni'),
   'nyandarua-jobs':          ('Nyandarua, Kenya', 'Jobs in Nyandarua'),
   'kirinyaga-jobs':          ('Kirinyaga, Kenya', 'Jobs in Kirinyaga'),
   'muranga-jobs':             ("Murang'a, Kenya", "Jobs in Murang'a"),
   'kiambu-jobs':             ('Kiambu, Kenya', 'Jobs in Kiambu'),
   'turkana-jobs':            ('Turkana, Kenya', 'Jobs in Turkana'),
   'west-pokot-jobs':         ('West Pokot, Kenya', 'Jobs in West Pokot'),
   'samburu-jobs':            ('Samburu, Kenya', 'Jobs in Samburu'),
   'trans-nzoia-jobs':        ('Trans Nzoia, Kenya', 'Jobs in Trans Nzoia'),
   'uasin-gishu-jobs':        ('Uasin Gishu, Kenya', 'Jobs in Uasin Gishu'),
   'elgeyo-marakwet-jobs':    ('Elgeyo Marakwet, Kenya', 'Jobs in Elgeyo Marakwet'),
   'nandi-jobs':              ('Nandi, Kenya', 'Jobs in Nandi'),
   'baringo-jobs':            ('Baringo, Kenya', 'Jobs in Baringo'),
   'laikipia-jobs':           ('Laikipia, Kenya', 'Jobs in Laikipia'),
   'narok-jobs':              ('Narok, Kenya', 'Jobs in Narok'),
   'bomet-jobs':              ('Bomet, Kenya', 'Jobs in Bomet'),
   'kakamega-jobs':           ('Kakamega, Kenya', 'Jobs in Kakamega'),
   'vihiga-jobs':             ('Vihiga, Kenya', 'Jobs in Vihiga'),
   'bungoma-jobs':            ('Bungoma, Kenya', 'Jobs in Bungoma'),
   'busia-jobs':              ('Busia, Kenya', 'Jobs in Busia'),
   'siaya-jobs':              ('Siaya, Kenya', 'Jobs in Siaya'),
   'homa-bay-jobs':           ('Homa Bay, Kenya', 'Jobs in Homa Bay'),
   'migori-jobs':             ('Migori, Kenya', 'Jobs in Migori'),
   'nyamira-jobs':            ('Nyamira, Kenya', 'Jobs in Nyamira'),
}


def location_jobs(request, slug):
    """SEO landing page: /jobs/location/<slug>/ (e.g. nairobi-jobs)."""
    if slug not in LOCATION_SLUGS:
        raise Http404('Unknown location slug')
    location, heading = LOCATION_SLUGS[slug]
    jobs_qs = _seo_jobs_qs(location=location)

    total_count = jobs_qs.count()
    paginator = Paginator(jobs_qs, JOBS_PER_PAGE)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    return render(request, 'jobs/seo_landing.html', {
        'jobs': page_obj,
        'page_obj': page_obj,
        'paginator': paginator,
        'total_count': total_count,
        'heading': heading,
        'intro': (
            f'Find jobs in {heading.replace("Jobs in ", "")}. '
f'Explore {total_count} current job vacancies and review the application details.'
        ),
        'canonical_url': f'https://wera-iko.co.ke/jobs/location/{slug}/',
        'page_kind': 'location',
    })


# ============================================================
# Company Landing Pages
# ============================================================

def _slugify_company(name):
    """Convert a company name to a URL-safe slug."""
    return slugify(name or '')


def company_jobs(request, slug):
    """SEO landing page: /companies/<slug>/ (e.g. /companies/kcb-group/)."""
    all_jobs = Job.objects.filter(
        is_active=True,
        expires_at__gt=timezone.now(),
    ).order_by('-posted_date')

    jobs_list = [j for j in all_jobs if _slugify_company(j.company) == slug]

    if not jobs_list:
        possible = [
            j for j in all_jobs
            if slug.replace('-', '') in _slugify_company(j.company).replace('-', '')
            or _slugify_company(j.company).replace('-', '') in slug.replace('-', '')
        ]
        if possible:
            jobs_list = possible
        else:
            raise Http404(f'No jobs found for company: {slug}')

    display_name = jobs_list[0].company if jobs_list else slug.replace('-', ' ').title()
    total_count = len(jobs_list)

    paginator = Paginator(jobs_list, JOBS_PER_PAGE)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    return render(request, 'jobs/seo_landing.html', {
        'jobs': page_obj,
        'page_obj': page_obj,
        'paginator': paginator,
        'total_count': total_count,
        'heading': f'{display_name} Jobs in Kenya',
        'intro': (
            f'Explore {total_count} job vacancies listed for {display_name} in Kenya. '
'Review current openings, job requirements and application details.'
        ),
        'canonical_url': f'https://wera-iko.co.ke/companies/{slug}/',
        'page_kind': 'company',
    })

def companies_index(request):
    """Public index of all companies in the directory with pagination."""
    
    # Fetch all active organizations
    companies_list = Organization.objects.filter(is_active=True).annotate(
        open_jobs=Count('jobs', filter=Q(jobs__is_active=True, jobs__expires_at__gt=timezone.now()))
    ).order_by('-open_jobs', 'name')

    # Set up Pagination (40 per page)
    paginator = Paginator(companies_list, 40)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'jobs/companies_index.html', {
        'companies': page_obj,
        'page_obj': page_obj,
        'paginator': paginator,
        'total_companies': companies_list.count(),
        'total_jobs': Job.objects.filter(is_active=True, expires_at__gt=timezone.now()).count(),
    })

def company_detail(request, slug):
    """Public profile page for a single company."""
    company = get_object_or_404(Organization, slug=slug, is_active=True)
    
    # Get their active jobs
    active_jobs = Job.objects.filter(
        organization=company,
        is_active=True, 
        expires_at__gt=timezone.now()
    ).order_by('-posted_date')

    return render(request, 'jobs/company_detail.html', {
        'company': company,
        'active_jobs': active_jobs,
    })

def companies_by_industry(request, industry_slug):
    """Show companies filtered by industry (e.g., Manufacturing)."""
    # Convert slug (e.g., "manufacturing") back to title (e.g., "Manufacturing")
    INDUSTRY_MAP = {
        'manufacturing-in-kenya': 'Manufacturing',
        'technology-companies-in-kenya': 'Technology & IT',
        'telecommunications-in-kenya': 'Telecommunications',
        'banks-in-kenya': 'Banking & Finance',
        'insurance-companies-in-kenya': 'Insurance',
        'universities-in-kenya': 'Education & Universities',
        'hospitals-in-kenya': 'Healthcare & Hospitals',
        'pharmaceutical-companies-in-kenya': 'Pharmaceuticals',
        'ngos-in-kenya': 'NGO & Non-Profit',
        'government-agencies-in-kenya': 'Government & Public Sector',
        'retail-companies-in-kenya': 'Retail & E-commerce',
        'supermarkets-in-kenya': 'Supermarkets & Grocery',
        'hotels-in-kenya': 'Hospitality & Tourism',
        'construction-companies-in-kenya': 'Construction & Real Estate',
        'agricultural-companies-in-kenya': 'Agriculture & Agribusiness',
        'automotive-companies-in-kenya': 'Automotive & Transport',
        'vehicle-tracking-companies-in-kenya': 'Vehicle Tracking & Security',
        'logistics-companies-in-kenya': 'Logistics & Supply Chain',
        'law-firms-in-kenya': 'Legal & Professional Services',
        'energy-companies-in-kenya': 'Energy & Utilities',
        'media-companies-in-kenya': 'Media & Entertainment',
        'security-companies-in-kenya': 'Security Services',
    }

    if industry_slug not in INDUSTRY_MAP:
        raise Http404('Industry not found')

    industry_name = INDUSTRY_MAP[industry_slug]
    
    # Fetch companies in this industry
    companies = Organization.objects.filter(
        is_active=True, 
        industry=industry_name
    ).annotate(
        open_jobs=Count('jobs', filter=Q(jobs__is_active=True, jobs__expires_at__gt=timezone.now()))
    ).order_by('-open_jobs', 'name')

    return render(request, 'jobs/companies_by_industry.html', {
        'companies': companies,
        'industry_name': industry_name,
        'total_companies': companies.count(),
        'industry_slug': industry_slug,
    })
# ============================================================
# New Server-Rendered Pages (Clean URLs)
# ============================================================

# ============================================================
# Server-Rendered Guide Pages (For SEO & AdSense)
# ============================================================

def guide_list_page(request):
    """Serves the list of career guides in HTML for Google bots."""
    guides = Guide.objects.filter(is_published=True).order_by('-published_at')
    return render(request, 'jobs/guide_list.html', {'guides': guides})

def guide_detail_page(request, slug):
    """Serves a single guide in HTML."""
    guide = get_object_or_404(Guide, slug=slug, is_published=True)
    
    # Fetch 3 other guides to show at the bottom
    other_guides = Guide.objects.filter(is_published=True).exclude(pk=guide.pk).order_by('-published_at')[:3]
    
    # Convert the text content to HTML
    content_html = _render_full_description(guide.content)
    
    return render(request, 'jobs/guide_detail.html', {
        'guide': guide,
        'guide_content_html': content_html,
        'other_guides': other_guides,  # <--- We pass them here
    })
from .models import Article

def news_list(request):
    news = Article.objects.filter(is_published=True, article_type='NEWS').order_by('-published_at')
    paginator = Paginator(news, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'jobs/article_list.html', {
        'articles': page_obj, 
        'page_obj': page_obj,
        'page_title': 'Labour & Employment News in Kenya',
        'page_subtitle': 'Stay updated with the latest news on jobs, salaries, labour laws, and employment trends.'
    })

def blog_list(request):
    blogs = Article.objects.filter(is_published=True).exclude(article_type='NEWS').order_by('-published_at')
    paginator = Paginator(blogs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'jobs/article_list.html', {
        'articles': page_obj,
        'page_obj': page_obj,
        'page_title': 'Weraiko Blog & Videos',
        'page_subtitle': 'Career tips, personal insights, and video guides from our team.'
    })

def article_detail(request, slug):
    article = get_object_or_404(Article, slug=slug, is_published=True)
    content_html = _render_full_description(article.content)
    related = Article.objects.filter(is_published=True, article_type=article.article_type).exclude(pk=article.pk)[:3]
    
    # Extract the clean YouTube ID
    youtube_id = None
    if article.youtube_url:
        import re
        match = re.search(r'(?:youtu\.be/|youtube\.com/(?:watch\?v=|embed/|shorts/))([^&?/]+)', article.youtube_url)
        if match:
            youtube_id = match.group(1)

    return render(request, 'jobs/article_detail.html', {
        'article': article,
        'article_content_html': content_html,
        'related_articles': related,
        'youtube_id': youtube_id,
    })
def routes_index(request):
    """Displays the directory of all routes."""
    routes = Route.objects.all().order_by('-created_at')
    
    # You can add filtering by county here later if you want
    return render(request, 'jobs/routes_index.html', {
        'routes': routes,
        'page_title': 'How to Get There: Kenyan Routes & Directions',
        'page_subtitle': 'Find the easiest way to travel between major towns, cities, and estates in Kenya.'
    })

def route_detail(request, pk):
    """Displays the map and details for a specific route."""
    route = get_object_or_404(Route, pk=pk)
    
    # Create the Google Maps Embed URL dynamically based on the route
    # This uses the Google Maps Directions embed format
    map_query = f"{route.from_location} to {route.to_location}"
    if route.via_location:
        map_query += f" via {route.via_location}"
        
    return render(request, 'jobs/route_detail.html', {
        'route': route,
        'map_query': map_query,
    })
