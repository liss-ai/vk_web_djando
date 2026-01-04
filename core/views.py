import math
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import TemplateView, FormView, CreateView, UpdateView
from django.contrib.auth import login, logout
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.messages import get_messages

from core.models import Question, Answer, Tag, UserProfile
from core.forms import ProfileEditFormWithPassword, QuestionForm, LoginForm, SignupForm, AnswerForm


def paginate(objects_list, request, per_page=10):
    try:
        page = int(request.GET.get('page', 1))
    except (TypeError, ValueError):
        page = 1
    
    if page < 1:
        page = 1
    
    total_objects = len(objects_list)
    
    if total_objects == 0 or total_objects <= per_page:
        return {
            'objects': objects_list,
            'current_page': 1,
            'total_pages': 1,
            'pages': [],
            'has_previous': False,
            'has_next': False,
            'previous_page': None,
            'next_page': None,
            'show_pagination': False, 
        }
    
    total_pages = math.ceil(total_objects / per_page)
    
    if page > total_pages:
        page = total_pages
    
    start_index = (page - 1) * per_page
    end_index = start_index + per_page
    
    page_objects = objects_list[start_index:end_index]
    
    paginator_range = 2
    start_page = max(1, page - paginator_range)
    end_page = min(total_pages, page + paginator_range)
    
    pages = list(range(start_page, end_page + 1))
    
    return {
        'objects': page_objects,
        'current_page': page,
        'total_pages': total_pages,
        'pages': pages,
        'has_previous': page > 1,
        'has_next': page < total_pages,
        'previous_page': page - 1 if page > 1 else None,
        'next_page': page + 1 if page < total_pages else None,
        'show_pagination': total_pages > 1,  
    }


class BaseView:
    
    QUESTIONS_PER_PAGE = 3
    ANSWERS_PER_PAGE = 3
    
    def get_popular_tags(self):
        return Tag.get_popular_tags()
        
    def get_best_members(self):
        return UserProfile.get_best_members()
    
    def get_base_context(self, context):
        context['popular_tags'] = self.get_popular_tags()
        context['best_members'] = self.get_best_members()
        return context
    
    
class IndexView(BaseView, TemplateView):
    http_method_names = ['get',]
    template_name = 'core/index.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        questions = Question.get_new_questions()
        pagination_data = paginate(questions, self.request, self.QUESTIONS_PER_PAGE)
        
        context.update(pagination_data)
        return self.get_base_context(context)


class QuestionView(BaseView, TemplateView):
    http_method_names = ['get', 'post']
    template_name = 'core/question.html' 
    
    def get_question_id(self):
        return self.kwargs.get('question_id', None)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        question_id = self.get_question_id()
        if not question_id:
            return self.get_base_context(context)
        
        question = Question.get_question_by_id(question_id)
        if not question:
            return self.get_base_context(context)
            
        answers = Answer.get_answers_for_question(question_id)
        pagination_data = paginate(answers, self.request, self.ANSWERS_PER_PAGE)
        
        context.update(pagination_data)
        context['question'] = question
        context['answers_count'] = len(answers) 
        context['answer_form'] = AnswerForm()
        return self.get_base_context(context)

    def post(self, request, *args, **kwargs):
        """Обработка добавления ответа"""
        question_id = self.get_question_id()
        question = get_object_or_404(Question, id=question_id, is_active=True)
        
        if not request.user.is_authenticated:
            messages.error(request, 'You need to login to answer questions')
            return redirect('login')
        
        form = AnswerForm(
            request.POST,
            question=question,
            author=request.user
        )
        
        if form.is_valid():
            form.save()
            messages.success(request, 'Your answer has been posted!')
            return redirect('question', question_id=question_id)
        
        context = self.get_context_data(**kwargs)
        context['answer_form'] = form
        messages.error(request, 'Please correct the errors below')
        return render(request, self.template_name, context)


class TagView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/index.html' 
    
    def get_tag_name(self):
        return self.kwargs.get('tag_name', None)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tag_name = self.get_tag_name()
        
        if not tag_name:
            return self.get_base_context(context)
        
        questions = Question.get_questions_for_tag(tag_name)
        pagination_data = paginate(questions, self.request, self.QUESTIONS_PER_PAGE)
        
        context.update(pagination_data)
        context['is_tag_page'] = True
        context['current_tag'] = tag_name
        
        return self.get_base_context(context)


class HotView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/index.html' 
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        questions = Question.get_hot_questions()
        pagination_data = paginate(questions, self.request, self.QUESTIONS_PER_PAGE)
        
        context.update(pagination_data)
        context['is_hot_page'] = True 
        
        return self.get_base_context(context)


class LogoutView(BaseView, TemplateView):
    """View для выхода из системы"""
    def get(self, request, *args, **kwargs):
        logout(request)
        messages.success(request, 'You have been logged out successfully')
        return redirect('index')


class LoginView(BaseView, FormView):
    template_name = 'core/login.html'
    form_class = LoginForm
    success_url = reverse_lazy('index')
    
    def form_valid(self, form):
        user = form.user
        login(self.request, user)
        messages.success(self.request, f'Welcome back, {user.username}!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_base_context(context)


class SignupView(BaseView, CreateView):
    template_name = 'core/signup.html'
    form_class = SignupForm
    success_url = reverse_lazy('index')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, f'Welcome, {self.object.username}! Your account has been created.')
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_base_context(context)


class SettingsView(LoginRequiredMixin, BaseView, UpdateView):
    template_name = 'core/settings.html'
    form_class = ProfileEditFormWithPassword
    success_url = reverse_lazy('settings')
    
    def get_object(self, queryset=None):
        return self.request.user
    
    def form_valid(self, form):
        response = super().form_valid(form)
        
        if 'new_password1' in form.cleaned_data and form.cleaned_data['new_password1']:
            update_session_auth_hash(self.request, self.object)
            messages.success(self.request, 'Your password has been changed successfully!')
        else:
            messages.success(self.request, 'Your profile has been updated successfully!')
        
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['messages'] = get_messages(self.request)
        return self.get_base_context(context)


class AskView(LoginRequiredMixin, BaseView, CreateView):
    template_name = 'core/ask.html'
    form_class = QuestionForm
    success_url = reverse_lazy('index')
    
    def form_valid(self, form):
        form.instance.author = self.request.user
        messages.success(self.request, 'Your question has been posted successfully!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_base_context(context)