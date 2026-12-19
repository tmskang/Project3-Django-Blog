from django import forms

from .models import BlogPost


class PostForm(forms.ModelForm):
    """新增和编辑共用字段规则，作者由服务器决定。"""

    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': '文章标题'}),
            'text': forms.Textarea(attrs={'rows': 12, 'placeholder': '写下你的正文…'}),
        }
