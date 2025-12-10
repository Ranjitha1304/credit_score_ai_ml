"""
URL configuration for credit_score_prediction project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from users import views as user_views
from applications import views as app_views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Home page
    path('', app_views.home, name='home'),
    
    # User authentication
    path('register/', user_views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='users/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(template_name='users/logout.html'), name='logout'),
    path('profile/', user_views.profile, name='profile'),
    
    # Password change
    path('password-change/', 
         auth_views.PasswordChangeView.as_view(template_name='users/password_change.html'), 
         name='password_change'),
    path('password-change/done/', 
         auth_views.PasswordChangeDoneView.as_view(template_name='users/password_change_done.html'), 
         name='password_change_done'),
    
    # Applications
    path('', include('applications.urls')),
    
    # Predictions
    path('predictions/', include('predictions.urls')),
    
    # Analytics
    path('analytics/', include('analytics.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Admin site customization
admin.site.site_header = "Credit Score Prediction Admin"
admin.site.site_title = "Credit Score Prediction Admin Portal"
admin.site.index_title = "Welcome to Credit Score Prediction Admin Portal"