from django.urls import path
from .views import ClientListView, ClientCreateView, ClientUpdateView
from django.urls import path
from .views import export_clients_pdf 
from .views import (
    ClientListView, 
    ClientCreateView, 
    ClientUpdateView,
    export_clients_csv  # Make sure to import the export function
)
urlpatterns = [
      path('', ClientListView.as_view(), name='client_list'),
    path('export/', export_clients_csv, name='export_clients'),
    path('', ClientListView.as_view(), name='client_list'),
    path('new/', ClientCreateView.as_view(), name='client_create'),
    path('<int:pk>/edit/', ClientUpdateView.as_view(), name='client_update'),
        path('export-pdf/', export_clients_pdf, name='export_pdf'),
]