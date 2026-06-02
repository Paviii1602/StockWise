// StockWise - Main JavaScript
// Handles: Sidebar, Toasts, PWA Registration, Install Prompt

document.addEventListener('DOMContentLoaded', () => {

    // =============================================
    // 1. SIDEBAR TOGGLE (Mobile & Tablet)
    // =============================================
    const sidebar = document.querySelector('.sidebar');
    const toggleBtn = document.getElementById('nav-toggle-btn');
    const overlay = document.getElementById('sidebar-overlay');

    function openSidebar() {
        if (sidebar) sidebar.classList.add('active');
        if (overlay) overlay.classList.add('active');
        document.body.style.overflow = 'hidden'; // prevent bg scroll
    }

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove('active');
        if (overlay) overlay.classList.remove('active');
        document.body.style.overflow = '';
    }

    if (toggleBtn) {
        toggleBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            const isOpen = sidebar && sidebar.classList.contains('active');
            if (isOpen) closeSidebar(); else openSidebar();
        });
    }

    // Close sidebar when tapping the overlay
    if (overlay) {
        overlay.addEventListener('click', closeSidebar);
    }

    // Close sidebar on ESC key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') closeSidebar();
    });

    // =============================================
    // 2. FLASH TOAST AUTO-DISMISS SYSTEM
    // =============================================
    const toasts = document.querySelectorAll('.toast');
    toasts.forEach(toast => {
        const closeBtn = toast.querySelector('.toast-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => dismissToast(toast));
        }
        setTimeout(() => dismissToast(toast), 4500);
    });

    // =============================================
    // 3. SERVICE WORKER REGISTRATION (PWA Core)
    // =============================================
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/service-worker.js', { scope: '/' })
            .then((registration) => {
                console.log('[SW] StockWise Service Worker registered:', registration.scope);
            })
            .catch((error) => {
                console.warn('[SW] Service Worker registration failed:', error);
            });
    }

    // =============================================
    // 4. PWA INSTALL PROMPT (Android Chrome)
    // =============================================
    let deferredPrompt = null;
    const installBanner = document.getElementById('pwa-install-banner');
    const installBtn = document.getElementById('btn-pwa-install');
    const dismissBtn = document.getElementById('btn-pwa-dismiss');

    // Catch the browser's install prompt event
    window.addEventListener('beforeinstallprompt', (e) => {
        e.preventDefault(); // don't auto-show browser's prompt
        deferredPrompt = e;

        // Only show our custom banner if user hasn't dismissed it before
        const dismissed = localStorage.getItem('pwa-install-dismissed');
        if (!dismissed && installBanner) {
            // Show after a small delay so user can see the app first
            setTimeout(() => {
                installBanner.classList.add('visible');
            }, 3000);
        }
    });

    // User clicks "Install"
    if (installBtn) {
        installBtn.addEventListener('click', async () => {
            if (!deferredPrompt) return;
            deferredPrompt.prompt();
            const { outcome } = await deferredPrompt.userChoice;
            console.log('[PWA] Install outcome:', outcome);
            deferredPrompt = null;
            if (installBanner) installBanner.classList.remove('visible');
        });
    }

    // User clicks "Not now"
    if (dismissBtn) {
        dismissBtn.addEventListener('click', () => {
            if (installBanner) installBanner.classList.remove('visible');
            localStorage.setItem('pwa-install-dismissed', '1');
        });
    }

    // Hide banner if app is already installed (standalone mode)
    if (window.matchMedia('(display-mode: standalone)').matches) {
        if (installBanner) installBanner.style.display = 'none';
        console.log('[PWA] Running as installed app');
    }

    // =============================================
    // 5. ACTIVE BOTTOM NAV HIGHLIGHT
    // =============================================
    // Handled by Jinja template classes, but also do JS fallback
    const currentPath = window.location.pathname;
    const bottomNavItems = document.querySelectorAll('.bottom-nav-item');
    bottomNavItems.forEach(item => {
        const href = item.getAttribute('href');
        if (href && currentPath.startsWith(href) && href !== '/') {
            item.classList.add('active');
        } else if (href === '/' && currentPath === '/') {
            item.classList.add('active');
        }
    });

});

// =============================================
// UTILITY: Dismiss a toast notification
// =============================================
function dismissToast(toast) {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    setTimeout(() => { if (toast.parentNode) toast.remove(); }, 300);
}
