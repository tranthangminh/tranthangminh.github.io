(function () {
    'use strict';
    if (!window.sharedI18n || typeof window.sharedI18n.registerTranslations !== 'function') return;

    window.sharedI18n.registerTranslations('vi', {
        filesPage: {
            metaTitle: 'Tải File | Trần Thắng Minh',
            title: 'Tải File',
            upload: 'Thêm file',
            openGitHub: 'Mở trên GitHub',
            confirmOverwrite: 'Các file này đã có. Ghi đè?',
            uploadStatus: {
                waiting: 'Đang chờ',
                uploading: 'Đang tải lên...',
                processing: 'Đã tải lên, đang xử lý (khoảng 1 phút)',
                slow: 'Đã tải lên nhưng chưa hiện. Tải lại trang sau ít phút.',
                skipped: 'Bỏ qua, giữ file cũ',
                tooLarge: 'Quá 25 MB, hãy push bằng GitHub Desktop',
                hiddenName: 'Tên không được bắt đầu bằng dấu chấm',
                noPermission: 'Token không có quyền ghi repo files',
                failed: 'Tải lên lỗi, hãy thử lại'
            },
            token: {
                title: 'Nhập token GitHub',
                create: 'Tạo token trên GitHub',
                stepRepo: 'Mục Repository access: chọn Only select repositories, rồi chọn repo files.',
                stepCopy: 'Bấm Generate token, copy rồi dán vào ô bên dưới.',
                label: 'Token',
                format: 'Token bắt đầu bằng github_pat_',
                remember: 'Nhớ trên máy này (đừng chọn trên máy công ty)',
                cancel: 'Hủy',
                save: 'Tiếp tục',
                forget: 'Quên token',
                invalid: 'Token sai hoặc đã hết hạn. Hãy nhập token khác.'
            },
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
            openGitHub: 'Open on GitHub',
            confirmOverwrite: 'These files already exist. Overwrite them?',
            uploadStatus: {
                waiting: 'Waiting',
                uploading: 'Uploading...',
                processing: 'Uploaded, processing (about 1 minute)',
                slow: 'Uploaded but not listed yet. Reload the page in a few minutes.',
                skipped: 'Skipped, old file kept',
                tooLarge: 'Over 25 MB, push it with GitHub Desktop',
                hiddenName: 'The name cannot start with a dot',
                noPermission: 'The token cannot write to the files repo',
                failed: 'Upload failed, try again'
            },
            token: {
                title: 'Enter a GitHub token',
                create: 'Create a token on GitHub',
                stepRepo: 'Under Repository access, choose Only select repositories, then the files repo.',
                stepCopy: 'Click Generate token, copy it and paste it below.',
                label: 'Token',
                format: 'The token starts with github_pat_',
                remember: 'Remember on this computer (not on a work computer)',
                cancel: 'Cancel',
                save: 'Continue',
                forget: 'Forget token',
                invalid: 'The token is wrong or has expired. Enter another one.'
            },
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
