from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from core.models import UserProfile, Question, Tag, Answer
# Register your models here.


@admin.register(UserProfile)
class UserAdmin(UserAdmin):
    list_display = ('id', 'username', 'email')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'is_active', 'created_at', 'updated_at')

    class AnswerInline(admin.TabularInline):
        model = Answer
        extra = 0

    inlines = (AnswerInline, )


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ('question', 'author', 'is_active', 'created_at', 'updated_at')


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', )