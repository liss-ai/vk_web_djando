from django.urls import path

from core.views import IndexView, ask, question, login, signup

urlpatterns = [
    path('', IndexView.as_view()),
    path('ask/', ask),
    path('question/', question),
    path('signup/', signup),
    path('login/', login),
]