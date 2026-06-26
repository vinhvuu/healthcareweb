from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('doctors/', views.doctor_list_view, name='doctor_list'),
    path('doctors/<int:pk>/', views.doctor_detail_view, name='doctor_detail'),
    path('booking/create/<int:schedule_id>/', views.booking_create_view, name='booking_create'),
    path('dashboard/patient/', views.patient_dashboard_view, name='patient_dashboard'),
    path('dashboard/doctor/', views.doctor_dashboard_view, name='doctor_dashboard'),
    path('booking/<int:pk>/<str:action>/', views.booking_action_view, name='booking_action'),
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),
    path('services/', views.service_prices_view, name='service_prices'),
    path('lab/lookup/', views.lab_lookup_view, name='lab_lookup'),
    path('news/', views.news_list_view, name='news_list'),
    path('news/<slug:slug>/', views.news_detail_view, name='news_detail'),
    path('doctor/booking/<int:booking_id>/test-result/', views.doctor_test_result_view, name='doctor_test_result'),
]
