"""
URL configuration for applications app
"""
from django.urls import path
from . import views
from . import officer_views

urlpatterns = [
    # Applicant URLs
    path('dashboard/', views.dashboard, name='dashboard'),
    path('apply/', views.apply_loan, name='apply_loan'),
    path('quick-predict/', views.quick_predict, name='quick_predict'),
    path('applications/', views.application_list, name='application_list'),
    path('applications/<uuid:application_id>/', views.application_detail, name='application_detail'),
    path('applications/<uuid:application_id>/submit/', views.submit_application, name='submit_application'),
    
    # Officer URLs
    path('officer/dashboard/', officer_views.officer_dashboard, name='officer_dashboard'),
    path('officer/review/<uuid:application_id>/', officer_views.review_application, name='review_application'),
    path('officer/bulk-actions/', officer_views.bulk_actions, name='bulk_actions'),
    path('officer/analytics/', officer_views.officer_analytics, name='officer_analytics'),
    path('officer/documents/<uuid:application_id>/', officer_views.view_documents, name='view_documents'),

    path('document/delete/<int:document_id>/', views.delete_document, name='delete_document'),
    

]