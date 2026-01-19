import json
import math
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import TemplateView, FormView, CreateView, UpdateView, View
from django.contrib.auth import login, logout
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.messages import get_messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.db import transaction

from core.models import Question, Answer, Tag, UserProfile, QuestionVote, AnswerVote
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

from core.caches import TagCache, BestUsersCache

class BaseView:
    
    QUESTIONS_PER_PAGE = 3
    ANSWERS_PER_PAGE = 3
    
    def get_popular_tags(self):
        return TagCache.get_popular_tags()
        
    def get_best_members(self):
        return BestUsersCache.get_best_users()
    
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
        
        if self.request.user.is_authenticated:
            question_user_vote = question.get_user_vote_status(self.request.user)
            context['question_user_vote'] = question_user_vote
            
            for answer in pagination_data['objects']:
                answer.user_vote = answer.get_user_vote_status(self.request.user)
                answer.can_mark_correct = (question.author == self.request.user)
        
        if self.request.user.is_authenticated:
            question_user_vote = question.get_user_vote_status(self.request.user)
            context['question_user_vote'] = question_user_vote
            
            for answer in answers:
                answer.user_vote = answer.get_user_vote_status(self.request.user)

        context.update(pagination_data)
        context['question'] = question
        context['answers_count'] = len(answers)
        context['answer_form'] = AnswerForm()
        context['user_is_author'] = self.request.user.is_authenticated and question.author == self.request.user
        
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
            answer = form.save()
            
            from centrifuge.question_channel import notify_new_answer
            notify_new_answer(answer)
            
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


# API View для голосования за вопросы (используем ваши модели)
class QuestionVoteAPIView(LoginRequiredMixin, View):
    """API для голосования за вопросы (upvote/downvote)"""
    
    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def post(self, request, question_id):
        try:
            data = json.loads(request.body)
            vote_type = data.get('vote_type')  # 'up' или 'down'
            
            if vote_type not in ['up', 'down']:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid vote type. Must be "up" or "down"'
                }, status=400)
            
            question = get_object_or_404(Question, id=question_id, is_active=True)
            
            if question.author == request.user:
                return JsonResponse({
                    'success': False,
                    'error': 'You cannot vote for your own question'
                }, status=403)
            
            is_negative = (vote_type == 'down')
            
            with transaction.atomic():
                if vote_type == 'up':
                    vote = question.upvote(request.user)
                else:
                    vote = question.downvote(request.user)
                
                vote_data = question.get_vote_data(request.user)
                
                return JsonResponse({
                    'success': True,
                    'message': 'Vote processed successfully',
                    'vote_data': vote_data
                })
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


class AnswerVoteAPIView(LoginRequiredMixin, View):
    """API для голосования за ответы (upvote/downvote)"""
    
    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def post(self, request, answer_id):
        try:
            data = json.loads(request.body)
            vote_type = data.get('vote_type')  # 'up' или 'down'
            
            if vote_type not in ['up', 'down']:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid vote type. Must be "up" or "down"'
                }, status=400)
            
            answer = get_object_or_404(Answer, id=answer_id, is_active=True)
            
            if answer.author == request.user:
                return JsonResponse({
                    'success': False,
                    'error': 'You cannot vote for your own answer'
                }, status=403)
            
            is_negative = (vote_type == 'down')
            
            with transaction.atomic():
                if vote_type == 'up':
                    vote = answer.upvote(request.user)
                else:
                    vote = answer.downvote(request.user)
                
                vote_data = answer.get_vote_data(request.user)
                
                return JsonResponse({
                    'success': True,
                    'message': 'Vote processed successfully',
                    'vote_data': vote_data
                })
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


class MarkCorrectAnswerAPIView(LoginRequiredMixin, View):
    """API для отметки ответа как правильного"""
    
    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def post(self, request, answer_id):
        try:
            data = json.loads(request.body)
            question_id = data.get('question_id')
            mark_as_correct = data.get('mark_as_correct', True)
            
            if not question_id:
                return JsonResponse({
                    'success': False,
                    'error': 'Question ID is required'
                }, status=400)
            
            answer = get_object_or_404(Answer, id=answer_id, is_active=True)
            question = get_object_or_404(Question, id=question_id, is_active=True)
            
            if answer.question != question:
                return JsonResponse({
                    'success': False,
                    'error': 'Answer does not belong to this question'
                }, status=400)
            
            if question.author != request.user:
                return JsonResponse({
                    'success': False,
                    'error': 'Only question author can mark answers as correct'
                }, status=403)
            
            with transaction.atomic():
                if mark_as_correct:
                    answer.mark_as_correct()
                    message = 'Answer marked as correct'
                else:
                    answer.unmark_as_correct()
                    message = 'Answer unmarked as correct'
                
                return JsonResponse({
                    'success': True,
                    'message': message,
                    'data': {
                        'answer_id': answer.id,
                        'is_correct': answer.is_correct,
                        'question_id': question.id
                    }
                })
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)