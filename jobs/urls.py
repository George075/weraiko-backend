from django.urls import path
from . import views

urlpatterns = [
    # API Routes
    path('api/jobs/', views.job_list, name='job_list'),
    path('api/jobs/<int:pk>/', views.job_detail, name='job_detail'),
    path('api/jobs/<int:pk>/apply/', views.job_apply, name='job_apply'),
    path('api/guides/', views.guide_list, name='guide_list_api'),
    path('api/guides/<slug:slug>/', views.guide_detail, name='guide_detail_api'),

    # Existing Server-Rendered Routes
    path('job/<slug:slug>/', views.job_page, name='job_page'),
    path('jobs/education/<slug:slug>/', views.education_jobs, name='education_jobs'),
    path('jobs/category/<slug:slug>/', views.category_jobs, name='category_jobs'),
    path('jobs/location/<slug:slug>/', views.location_jobs, name='location_jobs'),
    path('companies/', views.companies_index, name='companies_index'),
    path('companies/industry/<slug:industry_slug>/', views.companies_by_industry, name='companies_by_industry'),
    path('companies/<slug:slug>/', views.company_detail, name='company_detail'),

    # NEW: Guides Backend (For SEO & AdSense)
    path('guides/', views.guide_list_page, name='guide_list'),
    path('guides/<slug:slug>/', views.guide_detail_page, name='guide_detail'),
    path('news/', views.news_list, name='news_list'),
    path('blog/', views.blog_list, name='blog_list'),
    path('news/<slug:slug>/', views.article_detail, name='article_detail'),
    path('blog/<slug:slug>/', views.article_detail, name='article_detail_blog'),
    path('how-to-get-there/', views.routes_index, name='routes_index'),
    path('how-to-get-there/<int:pk>/', views.route_detail, name='route_detail'),
]
