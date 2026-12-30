(function () {
    'use strict';

    const API_URL = 'https://api.github.com/repos/tranthangminh/files/contents/public';
    const TOKEN_KEY = 'files_github_token';
    const MAX_BYTES = 25 * 1024 * 1024;
    const PUBLISH_CHECK_MS = 10000;
    const PUBLISH_CHECK_LIMIT = 30;

    const { escapeHtml } = window.sharedUtils;
    const main = document.getElementById('mainContent');
    const uploadButton = document.getElementById('filesUpload');
    const fileInput = document.getElementById('filesInput');
    const rowsEl = document.getElementById('filesUploads');
    const forgetButton = document.getElementById('filesForgetToken');
    const dialog = document.getElementById('filesTokenDialog');
    const tokenForm = document.getElementById('filesTokenForm');
    const tokenInput = document.getElementById('filesTokenInput');
    const rememberInput = document.getElementById('filesTokenRemember');
    const tokenErrorEl = document.getElementById('filesTokenError');

    let rows = [];
    let filesAwaitingToken = [];
    let isUploading = false;
    let latestCommit = '';

    const t = (key) => window.sharedI18n.t('filesPage.' + key);
    const getToken = () => sessionStorage.getItem(TOKEN_KEY) || localStorage.getItem(TOKEN_KEY);

    function renderRows() {
        rowsEl.innerHTML = rows.map((row) => '<li class="files-row">' +
            '<span class="files-name">' + escapeHtml(row.name) + '</span>' +
            '<span class="files-meta">' + escapeHtml(t('uploadStatus.' + row.status)) + '</span></li>').join('');
    }

    function forgetToken() {
        sessionStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(TOKEN_KEY);
        forgetButton.hidden = true;
    }

    function askToken(files, error) {
        filesAwaitingToken = files;
        tokenErrorEl.textContent = error;
        if (!dialog.open) dialog.showModal();
    }

    async function callGitHub(path, options) {
        const response = await fetch(API_URL + path, {
            cache: 'no-store',
            headers: { Accept: 'application/vnd.github+json', Authorization: 'Bearer ' + getToken() },
            ...options
        });
        if (!response.ok) throw Object.assign(new Error('GitHub API: HTTP ' + response.status), { status: response.status });
        return response.json();
    }

    // Git drops an empty folder, so a missing public/ only means there are no files yet
    async function getExistingShas() {
        const entries = await callGitHub('?ref=main').catch((error) => {
            if (error.status === 404) return [];
            throw error;
        });
        return new Map(entries.map((entry) => [entry.name, entry.sha]));
    }

    function readBase64(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result.split(',')[1] || '');
            reader.onerror = () => reject(reader.error);
            reader.readAsDataURL(file);
        });
    }

    async function uploadRow(row, sha) {
        row.status = 'uploading';
        renderRows();
        try {
            const result = await callGitHub('/' + encodeURIComponent(row.name), {
                method: 'PUT',
                body: JSON.stringify({
                    message: (sha ? 'Update ' : 'Add ') + row.name,
                    content: await readBase64(row.file),
                    branch: 'main',
                    sha
                })
            });
            row.status = 'processing';
            return result.commit.sha;
        } catch (error) {
            if (error.status === 401) throw error;
            console.error('[files] Could not upload ' + row.name + ':', error);
            row.status = error.status === 403 || error.status === 404 ? 'noPermission' : 'failed';
            return '';
        }
    }

    async function waitUntilPublished(commit) {
        latestCommit = commit;
        for (let check = 0; check < PUBLISH_CHECK_LIMIT; check++) {
            await new Promise((resolve) => setTimeout(resolve, PUBLISH_CHECK_MS));
            if (latestCommit !== commit) return;
            if (await window.filesPage.load().catch(() => '') === commit) {
                rows = rows.filter((row) => row.status !== 'processing');
                renderRows();
                return;
            }
        }
        rows.filter((row) => row.status === 'processing').forEach((row) => { row.status = 'slow'; });
        renderRows();
    }

    async function upload(files) {
        let commit = '';
        isUploading = true;
        uploadButton.disabled = true;
        rows = files.map((file) => {
            const name = file.name.normalize('NFC');
            const status = file.size > MAX_BYTES ? 'tooLarge' : name.startsWith('.') ? 'hiddenName' : 'waiting';
            return { file, name, status };
        });
        renderRows();

        try {
            const shas = await getExistingShas();
            const duplicates = rows.filter((row) => row.status === 'waiting' && shas.has(row.name));
            if (duplicates.length && !window.confirm(t('confirmOverwrite') + '\n\n' + duplicates.map((row) => row.name).join('\n'))) {
                duplicates.forEach((row) => { row.status = 'skipped'; });
            }
            // One by one: GitHub rejects parallel commits to the same branch
            for (const row of rows.filter((item) => item.status === 'waiting')) {
                commit = await uploadRow(row, shas.get(row.name)) || commit;
                renderRows();
            }
        } catch (error) {
            const unsent = rows.filter((row) => row.status === 'waiting' || row.status === 'uploading');
            if (error.status === 401) {
                rows = rows.filter((row) => !unsent.includes(row));
                forgetToken();
                askToken(unsent.map((row) => row.file), t('token.invalid'));
            } else {
                console.error('[files] Upload stopped:', error);
                unsent.forEach((row) => { row.status = 'failed'; });
            }
        }

        renderRows();
        isUploading = false;
        uploadButton.disabled = false;
        if (commit) waitUntilPublished(commit);
    }

    function start(files) {
        if (isUploading) return;
        if (!getToken()) askToken(files, '');
        else if (files.length) upload(files);
        else fileInput.click();
    }

    uploadButton.addEventListener('click', () => start([]));
    forgetButton.addEventListener('click', forgetToken);
    document.getElementById('filesTokenCancel').addEventListener('click', () => dialog.close());

    fileInput.addEventListener('change', () => {
        const files = [...fileInput.files];
        fileInput.value = '';
        if (files.length) start(files);
    });

    tokenForm.addEventListener('submit', () => {
        (rememberInput.checked ? localStorage : sessionStorage).setItem(TOKEN_KEY, tokenInput.value.trim());
        tokenForm.reset();
        forgetButton.hidden = false;
        start(filesAwaitingToken);
    });

    document.addEventListener('dragover', (event) => {
        if (!event.dataTransfer.types.includes('Files')) return;
        event.preventDefault();
        main.classList.add('is-dropping');
    });

    document.addEventListener('dragleave', (event) => {
        if (!event.relatedTarget) main.classList.remove('is-dropping');
    });

    document.addEventListener('drop', (event) => {
        main.classList.remove('is-dropping');
        if (!event.dataTransfer.files.length) return;
        event.preventDefault();
        start([...event.dataTransfer.files]);
    });

    window.sharedI18n.onChange(renderRows);
    forgetButton.hidden = !getToken();
})();
