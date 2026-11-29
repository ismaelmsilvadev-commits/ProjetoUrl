from django.urls import path

from . import views

app_name = 'urlapp'
urlpatterns = [
    path('', views.IndexView.as_view(), name='index'),
    path('links/', views.LinksView.as_view(), name='my_links'),
    path('links/<slug:code>/delete/', views.LinkDeleteView.as_view(), name='delete'),
    # O curinga do código fica por último para não capturar as rotas acima.
    path('<slug:code>', views.RedirectUrlView.as_view(), name='redirect'),
]
