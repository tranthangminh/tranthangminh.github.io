(function () {
    'use strict';

    var ROOT = '/files/';
    var i18n = window.sharedI18n;
    var escapeHtml = window.sharedUtils.escapeHtml;
    var searchInput = document.getElementById('filesSearch');
    var statusEl = document.getElementById('filesStatus');
    var listEl = document.getElementById('filesList');
    var files = [];
    var state = 'loading';

    window.initSharedPage({
        titleKey: 'filesPage.metaTitle',
        header: {
            rootId: 'sharedHeaderRoot',
            options: {
                homeHref: 'index.html',
                assetBase: '',
                productBaseHref: 'products.html',
                professionBaseHref: 'jobs/'
            }
        },
        contact: {
            rootId: 'sharedContactRoot',
            options: {
                pageClass: 'contact-page',
                id: 'contactSection',
                includeReveal: true,
                assetBase: ''
            }
        },
        headerMenus: {}
    });

    function t(key) {
        return i18n.t('filesPage.' + key);
    }

    function formatSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1048576) return (bytes / 1024).toFixed(0) + ' KB';
        return (bytes / 1048576).toFixed(1) + ' MB';
    }

    function toFile(path) {
        var name = path.slice(ROOT.length);
        var baseName = name.split('/').pop();
        var dot = baseName.lastIndexOf('.');
        return {
            name: name,
            baseName: baseName,
            type: dot > 0 ? baseName.slice(dot + 1).toUpperCase() : '',
            href: path.split('/').map(encodeURIComponent).join('/'),
            size: ''
        };
    }

    function rowHtml(file) {
        var meta = [file.type, file.size].filter(Boolean).join(' · ');
        return '<li class="files-row">' +
            '<span class="files-name">' + escapeHtml(file.name) + '</span>' +
            '<span class="files-meta">' + escapeHtml(meta) + '</span>' +
            '<a class="files-btn files-btn--primary" href="' + escapeHtml(file.href) + '" download="' + escapeHtml(file.baseName) + '" aria-label="' + escapeHtml(t('download') + ' ' + file.name) + '">' +
            '<span class="files-btn-icon" aria-hidden="true"></span>' +
            '<span>' + escapeHtml(t('download')) + '</span></a></li>';
    }

    function render() {
        var query = searchInput.value.trim().normalize('NFC').toLowerCase();
        var shown = files.filter(function (file) {
            return file.name.normalize('NFC').toLowerCase().indexOf(query) !== -1;
        });

        listEl.innerHTML = shown.map(rowHtml).join('');
        if (state !== 'ready') statusEl.textContent = t(state);
        else if (!files.length) statusEl.textContent = t('empty');
        else if (!shown.length) statusEl.textContent = t('noMatch');
        else statusEl.textContent = shown.length + ' ' + t('count');
    }

    // Compressed responses report the compressed length, so their size is left out.
    function loadSize(file) {
        return fetch(file.href, { method: 'HEAD' }).then(function (response) {
            var length = Number(response.headers.get('Content-Length'));
            if (response.ok && length && !response.headers.get('Content-Encoding')) {
                file.size = formatSize(length);
            }
        }).catch(function () {});
    }

    searchInput.addEventListener('input', render);
    i18n.onChange(render);
    render();

    fetch('files-list.json', { cache: 'no-cache' }).then(function (response) {
        if (!response.ok) throw new Error('HTTP ' + response.status);
        return response.json();
    }).then(function (paths) {
        files = paths.map(toFile).sort(function (a, b) {
            return a.name.localeCompare(b.name, 'vi', { numeric: true });
        });
        state = 'ready';
        render();
        return Promise.all(files.map(loadSize)).then(render);
    }).catch(function (error) {
        console.error('[files] Could not load the file list:', error);
        state = 'error';
        render();
    });
})();
