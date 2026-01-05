from django.urls import path

from core.views import (
    IndexView, TagView, QuestionView, SettingsView, HotView, 
    LoginView, SignupView, AskView, LogoutView,
    QuestionVoteAPIView, AnswerVoteAPIView, MarkCorrectAnswerAPIView
)

urlpatterns = [
    path('', IndexView.as_view(), name='index'), 
    path('tag/<str:tag_name>/', TagView.as_view(), name='tag'),
    path('hot/', HotView.as_view(), name='hot'),
    path('ask/', AskView.as_view(), name='ask'),
    path('question/<int:question_id>/', QuestionView.as_view(), name='question'),
    path('signup/', SignupView.as_view(), name='signup'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('settings/', SettingsView.as_view(), name='settings'),
    
    path('api/question/<int:question_id>/vote/', QuestionVoteAPIView.as_view(), name='question_vote_api'),
    path('api/answer/<int:answer_id>/vote/', AnswerVoteAPIView.as_view(), name='answer_vote_api'),
    path('api/answer/<int:answer_id>/mark_correct/', MarkCorrectAnswerAPIView.as_view(), name='mark_correct_api'),
]