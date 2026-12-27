(function () {
    'use strict';
    if (!window.sharedI18n || typeof window.sharedI18n.registerTranslations !== 'function') return;

    window.sharedI18n.registerTranslations('vi', {
        filesPage: {
            metaTitle: 'Tải File | Trần Thắng Minh',
            title: 'Tải File',
            upload: 'Thêm file',
            search: 'Tìm theo tên file',
            download: 'Tải xuống',
            loading: 'Đang tải danh sách...',
            empty: 'Chưa có file nào.',
            noMatch: 'Không có file nào khớp.',
            error: 'Không tải được danh sách file. Tải lại trang để thử lại.',
            count: 'file'
        }
    });

    window.sharedI18n.registerTranslations('en', {
        filesPage: {
            metaTitle: 'File Downloads | Trần Thắng Minh',
            title: 'File Downloads',
            upload: 'Add files',
            search: 'Search by file name',
            download: 'Download',
            loading: 'Loading the list...',
            empty: 'No files yet.',
            noMatch: 'No matching files.',
            error: 'Could not load the file list. Reload the page to try again.',
            count: 'file(s)'
        }
    });
})();
