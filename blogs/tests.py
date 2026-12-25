from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import PostForm
from .models import BlogPost


class RegistrationTests(TestCase):
    def setUp(self):
        self.url = reverse('register')
        self.data = {
            'username': 'new_writer',
            'password1': 'test-only-signup-73',
            'password2': 'test-only-signup-73',
        }

    def test_guest_can_find_registration_on_home_and_login(self):
        for url in [reverse('blogs:home'), reverse('login')]:
            self.assertContains(self.client.get(url), f'href="{self.url}"')
        response = self.client.get(self.url)
        self.assertContains(response, '注册并登录')
        self.assertEqual(list(response.context['form'].fields), ['username', 'password1', 'password2'])

    def test_register_logs_in_as_regular_user_and_allows_publishing(self):
        response = self.client.post(self.url, {**self.data, 'is_staff': '1', 'is_superuser': '1'})
        self.assertRedirects(response, reverse('blogs:home'))
        user = get_user_model().objects.get(username=self.data['username'])
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.check_password(self.data['password1']))
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)
        self.assertNotContains(self.client.get(reverse('blogs:home')), f'href="{self.url}"')
        self.client.post(reverse('blogs:new_post'), {'title': '第一篇', 'text': '正文'})
        self.assertEqual(BlogPost.objects.get().owner, user)

    def test_duplicate_username_and_invalid_passwords_are_rejected(self):
        User = get_user_model()
        User.objects.create_user(username='taken')
        for changes, field in [
            ({'username': 'taken'}, 'username'),
            ({'password2': 'does-not-match'}, 'password2'),
            ({'password1': '123', 'password2': '123'}, 'password2'),
        ]:
            with self.subTest(changes=changes):
                response = self.client.post(self.url, {**self.data, **changes})
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context['form'].errors)
                self.assertContains(response, 'class="errorlist"')
                self.assertNotIn('_auth_user_id', self.client.session)
                self.assertEqual(User.objects.count(), 1)

    def test_logged_in_user_cannot_replace_session_by_registering(self):
        user = get_user_model().objects.create_user(username='current')
        self.client.force_login(user)
        self.assertRedirects(self.client.get(self.url), reverse('blogs:home'))
        self.assertRedirects(self.client.post(self.url, self.data), reverse('blogs:home'))
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_registration_can_resume_publishing(self):
        new_post = reverse('blogs:new_post')
        response = self.client.get(new_post, follow=True)
        signup = f'{self.url}?next={new_post}'
        self.assertContains(response, f'href="{signup}"')
        self.assertRedirects(self.client.post(signup, self.data), new_post)

    def test_registration_ignores_external_redirect(self):
        response = self.client.post(f'{self.url}?next=https://example.com/', self.data)
        self.assertRedirects(response, reverse('blogs:home'))

    def test_registration_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(self.url, self.data).status_code, 403)
        self.assertFalse(get_user_model().objects.exists())


class BlogAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.author = User.objects.create_user(username='author', password='test-only-password-1')
        cls.other = User.objects.create_user(username='other', password='test-only-password-2')
        cls.post = BlogPost.objects.create(title='原始文章', text='原始正文', owner=cls.author)
        BlogPost.objects.filter(pk=cls.post.pk).update(date_added=timezone.now() - timedelta(days=1))
        cls.newer = BlogPost.objects.create(title='较新文章', text='新正文', owner=cls.other)

    def test_guest_can_read_home_and_detail_in_date_order(self):
        response = self.client.get(reverse('blogs:home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['posts']), [self.newer, self.post])
        self.assertContains(response, self.post.title)
        self.assertContains(response, self.newer.date_added.astimezone(timezone.get_current_timezone()).strftime('%Y-%m-%d'))
        response = self.client.get(reverse('blogs:detail', args=[self.post.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post.text)
        self.assertNotContains(response, '编辑文章')

    def test_guest_cannot_open_or_submit_write_forms(self):
        for url in [reverse('blogs:new_post'), reverse('blogs:edit_post', args=[self.post.pk])]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(response, f'{reverse("login")}?next={url}')
                response = self.client.post(url, {'title': '越权写入', 'text': '尝试'})
                self.assertRedirects(response, f'{reverse("login")}?next={url}')
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '原始文章')
        self.assertEqual(BlogPost.objects.count(), 2)

    def test_login_with_django_authentication_and_logout(self):
        response = self.client.post(reverse('login'), {'username': 'author', 'password': 'test-only-password-1'})
        self.assertRedirects(response, reverse('blogs:home'))
        self.assertEqual(int(self.client.session['_auth_user_id']), self.author.pk)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('blogs:home'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_new_form_is_empty_and_only_exposes_title_and_text(self):
        self.client.force_login(self.author)
        response = self.client.get(reverse('blogs:new_post'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['form'].initial.get('title'))
        self.assertEqual(list(PostForm().fields), ['title', 'text'])

    def test_create_sets_current_user_and_ignores_forged_owner(self):
        self.client.force_login(self.author)
        response = self.client.post(reverse('blogs:new_post'), {
            'title': '新增文章', 'text': '新增正文', 'owner': self.other.pk,
        })
        post = BlogPost.objects.get(title='新增文章')
        self.assertRedirects(response, reverse('blogs:detail', args=[post.pk]))
        self.assertEqual(post.owner_id, self.author.pk)
        self.assertEqual(BlogPost.objects.count(), 3)

    def test_create_requires_valid_title_and_text(self):
        self.client.force_login(self.author)
        response = self.client.post(reverse('blogs:new_post'), {'title': '', 'text': '正文'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors['title'])
        self.assertEqual(BlogPost.objects.count(), 2)

    def test_edit_form_loads_existing_post(self):
        self.client.force_login(self.author)
        response = self.client.get(reverse('blogs:edit_post', args=[self.post.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].initial['title'], self.post.title)
        self.assertEqual(response.context['form'].initial['text'], self.post.text)

    def test_author_edit_updates_same_row_and_keeps_owner(self):
        self.client.force_login(self.author)
        original_count = BlogPost.objects.count()
        original_date = BlogPost.objects.get(pk=self.post.pk).date_added
        response = self.client.post(reverse('blogs:edit_post', args=[self.post.pk]), {
            'title': '修改后的标题', 'text': '修改后的正文', 'owner': self.other.pk,
        })
        self.assertRedirects(response, reverse('blogs:detail', args=[self.post.pk]))
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '修改后的标题')
        self.assertEqual(self.post.owner_id, self.author.pk)
        self.assertEqual(self.post.date_added, original_date)
        self.assertEqual(BlogPost.objects.count(), original_count)
        self.assertContains(self.client.get(reverse('blogs:detail', args=[self.post.pk])), '修改后的标题')

    def test_invalid_edit_does_not_change_saved_content(self):
        self.client.force_login(self.author)
        response = self.client.post(reverse('blogs:edit_post', args=[self.post.pk]), {'title': '', 'text': '无效修改'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors['title'])
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '原始文章')
        self.assertEqual(self.post.text, '原始正文')

    def test_other_user_can_read_but_cannot_get_or_post_edit_form(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse('blogs:detail', args=[self.post.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '编辑文章')

        url = reverse('blogs:edit_post', args=[self.post.pk])
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, {'title': '越权修改', 'text': '尝试'}).status_code, 403)
        self.assertEqual(self.client.post(url, {'title': '', 'text': ''}).status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '原始文章')
        self.assertEqual(self.post.text, '原始正文')
        self.assertEqual(BlogPost.objects.count(), 2)

    def test_other_user_can_publish_and_edit_own_post(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('blogs:new_post')).status_code, 200)
        response = self.client.post(reverse('blogs:edit_post', args=[self.newer.pk]), {'title': '自己的更新', 'text': '新内容'})
        self.assertRedirects(response, reverse('blogs:detail', args=[self.newer.pk]))
        self.newer.refresh_from_db()
        self.assertEqual(self.newer.title, '自己的更新')

    def test_missing_post_returns_404(self):
        self.assertEqual(self.client.get(reverse('blogs:detail', args=[9999])).status_code, 404)
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(reverse('blogs:edit_post', args=[9999])).status_code, 404)

    def test_write_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.author)
        response = client.post(reverse('blogs:new_post'), {'title': '无令牌', 'text': '尝试'})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(BlogPost.objects.count(), 2)
