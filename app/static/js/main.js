document.addEventListener('DOMContentLoaded', () => {
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || '';

    /* ---------- Like buttons (AJAX) ---------- */
    document.querySelectorAll('.like-btn').forEach((btn) => {
        btn.addEventListener('click', async (e) => {
            e.preventDefault();
            if (btn.dataset.guest === 'true') {
                window.location.href = '/login';
                return;
            }

            const postId = btn.dataset.postId;
            try {
                const response = await fetch(`/post/${postId}/like`, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'fetch',
                        'X-CSRFToken': csrfToken,
                    },
                });
                if (!response.ok) throw new Error('like failed');
                const data = await response.json();

                btn.classList.toggle('liked', data.liked);
                const count = btn.querySelector('.likes-count');
                if (count) count.textContent = data.likes_count;

                document.querySelectorAll(`.like-btn[data-post-id="${postId}"]`).forEach((other) => {
                    other.classList.toggle('liked', data.liked);
                    const otherCount = other.querySelector('.likes-count');
                    if (otherCount) otherCount.textContent = data.likes_count;
                });
            } catch (err) {
                console.error(err);
            }
        });
    });

    /* ---------- Follow button (AJAX) ---------- */
    document.querySelectorAll('.follow-btn').forEach((btn) => {
        btn.addEventListener('click', async () => {
            const username = btn.dataset.username;
            try {
                const response = await fetch(`/${username}/follow`, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'fetch',
                        'X-CSRFToken': csrfToken,
                    },
                });
                if (!response.ok) throw new Error('follow failed');
                const data = await response.json();

                btn.dataset.following = data.following ? 'true' : 'false';
                btn.textContent = data.following ? 'Following ✓' : 'Follow';
                btn.classList.toggle('btn-primary', !data.following);
                btn.classList.toggle('btn-ghost', data.following);
            } catch (err) {
                console.error(err);
            }
        });
    });

    /* ---------- Confirmation dialogs ---------- */
    document.querySelectorAll('.confirm-delete').forEach((form) => {
        form.addEventListener('submit', (e) => {
            if (!confirm(form.dataset.message || 'Are you sure?')) {
                e.preventDefault();
            }
        });
    });

    /* ---------- Image upload preview ---------- */
    const input = document.getElementById('imageInput');
    const preview = document.getElementById('imagePreview');
    const placeholder = document.getElementById('uploadPlaceholder');
    const area = document.getElementById('uploadArea');

    if (input && preview) {
        const showPreview = (file) => {
            if (!file || !file.type.startsWith('image/')) return;
            const reader = new FileReader();
            reader.onload = (e) => {
                preview.src = e.target.result;
                preview.classList.remove('hidden');
                if (placeholder) placeholder.classList.add('hidden');
            };
            reader.readAsDataURL(file);
        };

        input.addEventListener('change', () => showPreview(input.files[0]));

        if (area) {
            area.addEventListener('click', () => input.click());
            ['dragover', 'dragenter'].forEach((evt) =>
                area.addEventListener(evt, (e) => {
                    e.preventDefault();
                    area.classList.add('dragover');
                }));
            ['dragleave', 'drop'].forEach((evt) =>
                area.addEventListener(evt, (e) => {
                    e.preventDefault();
                    area.classList.remove('dragover');
                }));
            area.addEventListener('drop', (e) => {
                const files = e.dataTransfer.files;
                if (files.length) {
                    input.files = files;
                    showPreview(files[0]);
                }
            });
        }
    }

    /* ---------- Auto-hide flashes ---------- */
    document.querySelectorAll('.flash').forEach((flash) => {
        setTimeout(() => {
            flash.style.transition = 'opacity .5s, transform .5s';
            flash.style.opacity = '0';
            flash.style.transform = 'translateY(-8px)';
            setTimeout(() => flash.remove(), 500);
        }, 4000);
    });
});

    /* ---------- Story viewer ---------- */
    const viewer = document.getElementById('storyViewer');
    if (viewer) {
        const slides = Array.from(viewer.querySelectorAll('.story-slide'));
        const segments = Array.from(viewer.querySelectorAll('.story-progress-seg'));
        const timeEl = document.getElementById('storyTime');
        const viewsEl = document.getElementById('storyViews');
        const deleteForm = document.getElementById('storyDeleteForm');
        let index = 0;
        let timer = null;
        const STORY_DURATION = 5000;

        const show = (i) => {
            if (i < 0 || i >= slides.length) {
                window.location.href = '/';
                return;
            }
            index = i;
            slides.forEach((slide, idx) => slide.classList.toggle('active', idx === i));
            segments.forEach((seg, idx) => {
                seg.classList.remove('active', 'done');
                if (idx < i) seg.classList.add('done');
            });

            const slide = slides[i];
            if (timeEl) timeEl.textContent = slide.dataset.timeago;

            if (viewsEl) {
                viewsEl.textContent = slide.dataset.own
                    ? `${slide.dataset.views} views`
                    : '';
            }
            if (deleteForm) {
                deleteForm.action = `/story/${slide.dataset.storyId}/delete`;
            }

            void segments[i].offsetWidth;
            segments[i].classList.add('active');

            clearTimeout(timer);
            timer = setTimeout(() => show(i + 1), STORY_DURATION);

            if (slide.dataset.own !== 'true') {
                fetch(`/story/${slide.dataset.storyId}/view`, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'fetch',
                        'X-CSRFToken': csrfToken,
                    },
                }).catch(() => {});
            }
        };

        document.getElementById('storyPrev').addEventListener('click', () => show(index - 1));
        document.getElementById('storyNext').addEventListener('click', () => show(index + 1));

        document.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowLeft') show(index - 1);
            if (e.key === 'ArrowRight') show(index + 1);
            if (e.key === 'Escape') window.location.href = '/';
        });

        show(0);
    }
