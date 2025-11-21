from django.urls import path
from . import views

urlpatterns = [
    # Authentication endpoints
    path('register/', views.register, name='user_register'),
    path('login/', views.login_view, name='user_login'),
    path('logout/', views.logout_view, name='user_logout'),
    
    # Profile endpoints
    path('profile/', views.profile, name='user_profile'),
    path('profile/update/', views.update_profile, name='user_profile_update'),
    path('profile/details/', views.UserProfileView.as_view(), name='user_profile_details'),
    
    # Password management
    path('change-password/', views.change_password, name='change_password'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/', views.reset_password, name='reset_password'),
]
