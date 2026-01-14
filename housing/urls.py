from django.urls import path
from . import views

app_name = 'housing'

urlpatterns = [
    path('', views.index, name='index'),
    path('list/', views.house_list, name='list'),
    path('house/<int:pk>/', views.house_detail, name='detail'),
    path('analysis/', views.analysis, name='analysis'),
    path('predict/', views.predict_price, name='predict'),
]
