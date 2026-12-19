from django.conf import settings
from django.db import models


class BlogPost(models.Model):
    """数据库中的一篇文章。"""

    title = models.CharField('标题', max_length=160)
    text = models.TextField('正文')
    date_added = models.DateTimeField('创建时间', auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='作者',
    )

    class Meta:
        ordering = ['-date_added', '-pk']
        verbose_name = '博文'
        verbose_name_plural = '博文'

    def __str__(self):
        return self.title
