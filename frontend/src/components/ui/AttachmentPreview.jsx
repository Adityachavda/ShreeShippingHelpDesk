import { useEffect, useState } from 'react';
import { Download, FileText } from 'lucide-react';

import { api } from '../../api/client.js';

export function AttachmentPreview({ file, compact = false }) {
  const [url, setUrl] = useState('');
  const isImage = file.content_type?.startsWith('image/');
  const downloadPath = file.download_url?.replace(/^\/api\/v1/, '') || file.download_url;
  const uploadedText = file.uploaded_by_name && file.created_at
    ? `Uploaded by ${file.uploaded_by_name} on ${new Date(file.created_at).toLocaleString()}`
    : '';

  useEffect(() => {
    let objectUrl = '';
    api
      .get(downloadPath, { responseType: 'blob' })
      .then((response) => {
        objectUrl = URL.createObjectURL(response.data);
        setUrl(objectUrl);
      })
      .catch(() => setUrl(''));
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [downloadPath]);

  if (isImage && url) {
    return (
      <div className={compact ? 'mt-2 block' : 'block'}>
        <a href={url} target="_blank" rel="noreferrer" title="Open image">
        <img
          src={url}
          alt={file.original_name}
          className={compact ? 'max-h-48 rounded-xl border border-slate-200 object-contain dark:border-slate-700' : 'max-h-64 rounded-xl border border-slate-200 object-contain dark:border-slate-700'}
        />
        </a>
        {uploadedText ? <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">{uploadedText}</p> : null}
      </div>
    );
  }

  return (
    <span className="inline-block">
    <a
      href={url || '#'}
      target="_blank"
      rel="noreferrer"
      className="mt-2 inline-flex items-center gap-2 rounded-xl bg-white px-3 py-2 text-xs font-bold text-brand-700 shadow-sm ring-1 ring-slate-200 dark:bg-slate-900 dark:text-blue-200 dark:ring-slate-700"
      download={file.original_name}
    >
      {url ? <Download size={14} /> : <FileText size={14} />}
      {file.original_name}
    </a>
    {uploadedText ? <span className="mt-1 block text-[11px] text-slate-500 dark:text-slate-400">{uploadedText}</span> : null}
    </span>
  );
}
