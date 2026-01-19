from django.urls import path

from centrifuge.views import CentrifugeTokenView

urlpatterns = [
    path('centrifuge/token/', CentrifugeTokenView.as_view(), name='centrifuge_token'),
]