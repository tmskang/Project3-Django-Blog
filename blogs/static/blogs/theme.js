const themeKey = 'kang-blog-theme';
const root = document.documentElement;

// 在页面绘制前恢复主题，避免深色模式下跳转页面时闪白。
function restoreTheme() {
    try {
        root.dataset.theme = localStorage.getItem(themeKey) === 'dark' ? 'dark' : 'light';
    } catch {
        // 浏览器禁用本地存储时，仍允许切换当前页。
    }
}

restoreTheme();

document.addEventListener('DOMContentLoaded', () => {
    const button = document.querySelector('.theme-toggle');

    function updateLabel() {
        const label = root.dataset.theme === 'dark' ? '切换到浅色模式' : '切换到深色模式';
        button.setAttribute('aria-label', label);
        button.title = label;
    }

    updateLabel();
    button.hidden = false;
    button.addEventListener('click', () => {
        root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
        updateLabel();
        try {
            localStorage.setItem(themeKey, root.dataset.theme);
        } catch {
            // 当前页已切换，浏览器无法保存偏好。
        }
    });

    window.addEventListener('pageshow', event => {
        if (event.persisted) {
            restoreTheme();
            updateLabel();
        }
    });
});
