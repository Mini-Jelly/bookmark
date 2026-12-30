function isSafeBookmarkUrl(value) {
    try {
        const url = new URL(value);
        return url.protocol === 'http:' || url.protocol === 'https:';
    } catch {
        return false;
    }
}

// 书签数据来自外部导入文件，必须用 textContent 防止 HTML 注入
function generateBookmarks(bookmarks, container) {
    bookmarks.forEach(bookmark => {
        if (bookmark.fname) {
            const folderElement = document.createElement('div');
            folderElement.classList.add('folder');

            const titleElement = document.createElement('div');
            titleElement.classList.add('folder-title');
            titleElement.textContent = bookmark.fname;

            const folderContent = document.createElement('div');
            folderContent.classList.add('folder-content');

            folderElement.append(titleElement, folderContent);
            container.appendChild(folderElement);
            generateBookmarks(Array.isArray(bookmark.content) ? bookmark.content : [], folderContent);

            titleElement.addEventListener('click', () => {
                folderElement.classList.toggle('open');
            });
        } else if (bookmark.name && bookmark.url && isSafeBookmarkUrl(bookmark.url)) {
            const bookmarkElement = document.createElement('div');
            bookmarkElement.classList.add('bookmark');

            const linkElement = document.createElement('a');
            linkElement.href = bookmark.url;
            linkElement.target = '_blank';
            linkElement.rel = 'noopener noreferrer';
            linkElement.textContent = bookmark.name;

            bookmarkElement.appendChild(linkElement);
            container.appendChild(bookmarkElement);
        }
    });
}

function base64ToBytes(base64) {
    const binary = atob(base64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
        bytes[i] = binary.charCodeAt(i);
    }
    return bytes;
}

function validatePayload(payload) {
    return payload
        && payload.version === 1
        && payload.kdf === 'PBKDF2-SHA256'
        && payload.cipher === 'AES-256-GCM'
        && Number.isInteger(payload.iterations)
        && payload.iterations > 0
        && payload.iterations <= 10000000
        && typeof payload.salt === 'string'
        && typeof payload.iv === 'string'
        && typeof payload.data === 'string';
}

async function decryptBookmarks(payload, password) {
    if (!validatePayload(payload)) {
        throw new Error('加密数据格式不受支持，请确认 data.json 由最新脚本生成');
    }

    const subtle = window.crypto.subtle;
    const keyMaterial = await subtle.importKey(
        'raw',
        new TextEncoder().encode(password),
        'PBKDF2',
        false,
        ['deriveKey']
    );
    const key = await subtle.deriveKey(
        {
            name: 'PBKDF2',
            salt: base64ToBytes(payload.salt),
            iterations: payload.iterations,
            hash: 'SHA-256'
        },
        keyMaterial,
        { name: 'AES-GCM', length: 256 },
        false,
        ['decrypt']
    );

    let decrypted;
    try {
        decrypted = await subtle.decrypt(
            { name: 'AES-GCM', iv: base64ToBytes(payload.iv) },
            key,
            base64ToBytes(payload.data)
        );
    } catch {
        throw new Error('密码错误或数据已损坏');
    }

    const bookmarks = JSON.parse(new TextDecoder().decode(decrypted));
    if (!Array.isArray(bookmarks)) {
        throw new Error('解密后的数据不是书签列表');
    }
    return bookmarks;
}

document.addEventListener('DOMContentLoaded', () => {
    const unlockForm = document.getElementById('unlockForm');
    const passwordInput = document.getElementById('passwordInput');
    const unlockButton = document.getElementById('unlockButton');
    const unlockPanel = document.getElementById('unlockPanel');
    const unlockStatus = document.getElementById('unlockStatus');
    const bookmarkList = document.getElementById('bookmarkList');

    let cachedPayload = null;
    let loadingPromise = null;

    function loadPayload() {
        if (cachedPayload) {
            return Promise.resolve(cachedPayload);
        }
        if (!loadingPromise) {
            loadingPromise = fetch('data.json', { cache: 'no-store' })
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP ${response.status}`);
                    }
                    return response.json();
                })
                .then(payload => {
                    cachedPayload = payload;
                    return payload;
                })
                .catch(error => {
                    loadingPromise = null;
                    throw new Error(`加密数据加载失败（${error.message}），请确认 data.json 与 index.html 在同一目录`);
                });
        }
        return loadingPromise;
    }

    if (!window.crypto || !window.crypto.subtle) {
        unlockButton.disabled = true;
        unlockStatus.textContent = '当前环境不支持加密解锁，请通过 HTTPS 或 localhost 访问。';
        return;
    }

    unlockForm.addEventListener('submit', async event => {
        event.preventDefault();
        const password = passwordInput.value;
        if (!password) {
            unlockStatus.textContent = '请输入密码';
            return;
        }

        unlockButton.disabled = true;
        unlockStatus.textContent = '正在解锁…';
        try {
            const payload = await loadPayload();
            const bookmarks = await decryptBookmarks(payload, password);
            passwordInput.value = '';
            bookmarkList.textContent = '';
            // 顶层只有单个文件夹（通常只有“书签栏”）时省去这层外壳，减少一次展开点击
            const items = bookmarks.length === 1 && bookmarks[0].fname && Array.isArray(bookmarks[0].content)
                ? bookmarks[0].content
                : bookmarks;
            if (items.length === 0) {
                const empty = document.createElement('p');
                empty.className = 'bookmark-status';
                empty.textContent = '暂无书签数据。';
                bookmarkList.appendChild(empty);
            } else {
                generateBookmarks(items, bookmarkList);
            }
            unlockStatus.textContent = '';
            unlockPanel.hidden = true;
            bookmarkList.hidden = false;
        } catch (error) {
            passwordInput.value = '';
            unlockStatus.textContent = error.message;
        } finally {
            unlockButton.disabled = false;
        }
    });
});
