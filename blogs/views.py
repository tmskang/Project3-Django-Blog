from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from .forms import PostForm
from .models import BlogPost


@sensitive_post_parameters('password1', 'password2')
@require_http_methods(['GET', 'POST'])
def register(request):
    if request.user.is_authenticated:
        return redirect('blogs:home')

    # 只允许继续访问发布页，避免根据任意 next 参数跳转。
    next_url = request.GET.get('next', '')
    if next_url != reverse('blogs:new_post'):
        next_url = ''

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect(next_url or 'blogs:home')
    else:
        form = UserCreationForm()

    return render(request, 'registration/register.html', {'form': form, 'next': next_url})


def home(request):
    posts = BlogPost.objects.select_related('owner').all()
    return render(request, 'blogs/home.html', {'posts': posts})


def detail(request, pk):
    post = get_object_or_404(BlogPost.objects.select_related('owner'), pk=pk)
    return render(request, 'blogs/detail.html', {'post': post})


@login_required
@require_http_methods(['GET', 'POST'])
def new_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.owner = request.user
            post.save()
            return redirect('blogs:detail', pk=post.pk)
    else:
        form = PostForm()

    return render(request, 'blogs/new_post.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST'])
def edit_post(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)

    # 在显示表单和处理 POST 之前，都先检查已登录用户是否为作者。
    if post.owner_id != request.user.pk:
        raise PermissionDenied('只有文章作者可以修改这篇文章。')

    if request.method == 'POST':
        form = PostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            return redirect('blogs:detail', pk=post.pk)
    else:
        form = PostForm(instance=post)

    return render(request, 'blogs/edit_post.html', {'form': form, 'post': post})
