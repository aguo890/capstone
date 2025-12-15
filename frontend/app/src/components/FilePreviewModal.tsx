import React, { useState, useEffect } from 'react';
import './FilePreviewModal.css';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import * as XLSX from 'xlsx';
import * as mammoth from 'mammoth';
import { marked } from 'marked';

interface FilePreviewModalProps {
    file: File | null;
    onClose: () => void;
}

const getLanguageFromFilename = (filename: string): string | null => {
    const extension = filename.split('.').pop()?.toLowerCase();
    switch (extension) {
        case 'py': return 'python';
        case 'js': return 'javascript';
        case 'jsx': return 'jsx';
        case 'ts': return 'typescript';
        case 'tsx': return 'tsx';
        case 'css': return 'css';
        case 'html': return 'html';
        case 'json': return 'json';
        case 'md': return 'markdown';
        // Added more common academic/coding languages
        case 'java': return 'java';
        case 'c': return 'c';
        case 'cpp': return 'cpp';
        case 'xml': return 'xml';
        case 'sh': return 'shell';
        default: return null; // Fallback for .txt and unknown extensions
    }
};

const UNSUPPORTED_MIME_TYPES = [
    'application/zip',
    'application/x-rar-compressed',
    'application/octet-stream', // Generic binary
    'application/msword', // .doc (old format, not easily parsable)
];

export const FilePreviewModal: React.FC<FilePreviewModalProps> = ({ file, onClose }) => {
    const [previewContent, setPreviewContent] = useState<string>('Loading...');

    useEffect(() => {
        if (!file) return;

        setPreviewContent('Loading...');
        let objectUrl: string | null = null;
        const fileExtension = file.name.split('.').pop()?.toLowerCase();

        // Debugging line to see what the browser reports
        console.log(`File Preview: Name='${file.name}', Type='${file.type}', Extension='${fileExtension}'`);

        // Allow certain extensions to bypass a generic/unsupported MIME type
        const isPreviewableByExtension = ['docx', 'xlsx', 'csv', 'md'].includes(fileExtension || '');
        const isUnsupported = UNSUPPORTED_MIME_TYPES.some(type => file.type.startsWith(type));

        if (isUnsupported && !isPreviewableByExtension) {
            setPreviewContent('Preview is not available for this file type.');
            return;
        }

        // Handle types that use Object URLs (images, pdfs, audio, video)
        if (file.type.startsWith('image/') || file.type === 'application/pdf' || file.type.startsWith('audio/') || file.type.startsWith('video/')) {
            objectUrl = URL.createObjectURL(file);
            setPreviewContent(objectUrl);
        }
        // Handle types that need ArrayBuffer parsing (Excel, Word)
        else if (fileExtension === 'xlsx' || file.type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet') {
            const reader = new FileReader();
            reader.onload = (e) => {
                try {
                    const data = e.target?.result;
                    const workbook = XLSX.read(data, { type: 'array' });
                    const firstSheetName = workbook.SheetNames[0];
                    const worksheet = workbook.Sheets[firstSheetName];
                    const html = XLSX.utils.sheet_to_html(worksheet);
                    setPreviewContent(html);
                } catch (error) {
                    console.error("Error parsing XLSX file:", error);
                    setPreviewContent('Error reading or parsing Excel file.');
                }
            };
            reader.onerror = () => setPreviewContent('Error reading file.');
            reader.readAsArrayBuffer(file);
        } else if (fileExtension === 'docx' || file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document') {
            const reader = new FileReader();
            reader.onload = async (e) => {
                try {
                    const arrayBuffer = e.target?.result as ArrayBuffer;
                    const result = await mammoth.convertToHtml({ arrayBuffer });
                    setPreviewContent(result.value);
                } catch (error) {
                    console.error("Error parsing DOCX file:", error);
                    setPreviewContent('Error reading or parsing Word document.');
                }
            };
            reader.onerror = () => setPreviewContent('Error reading file.');
            reader.readAsArrayBuffer(file);
        }
        // Handle types that need text parsing (CSV, Markdown, Code, Plain Text)
        else {
            const reader = new FileReader();
            reader.onload = async (e) => {
                const text = e.target?.result as string || 'Cannot display content for this file type.';
                if (fileExtension === 'csv') {
                    try {
                        const workbook = XLSX.read(text, { type: 'string' });
                        const firstSheetName = workbook.SheetNames[0];
                        const worksheet = workbook.Sheets[firstSheetName];
                        const html = XLSX.utils.sheet_to_html(worksheet);
                        setPreviewContent(html);
                    } catch (error) {
                        console.error("Error parsing CSV file:", error);
                        setPreviewContent('Error reading or parsing CSV file.');
                    }
                } else if (fileExtension === 'md') {
                    try {
                        const html = await marked.parse(text);
                        setPreviewContent(html);
                    } catch (error) {
                        console.error("Error parsing Markdown file:", error);
                        setPreviewContent('Error reading or parsing Markdown file.');
                    }
                } else {
                    setPreviewContent(text);
                }
            };
            reader.onerror = () => setPreviewContent('Error reading file.');
            reader.readAsText(file);
        }

        return () => {
            if (objectUrl) {
                URL.revokeObjectURL(objectUrl);
            }
        };
    }, [file]);

    const language = getLanguageFromFilename(file?.name || '');

    const renderPreview = () => {
        if (!file) return null;
        const fileExtension = file.name.split('.').pop()?.toLowerCase();

        if (previewContent === 'Loading...' || previewContent.startsWith('Error') || previewContent === 'Preview is not available for this file type.') {
            return <p style={{ padding: '20px', color: '#ccc' }}>{previewContent}</p>;
        }

        // Media Previews
        if (file.type.startsWith('image/')) return <img src={previewContent} alt={file.name} className="preview-image" />;
        if (file.type.startsWith('audio/')) return <audio src={previewContent} controls className="preview-audio" />;
        if (file.type.startsWith('video/')) return <video src={previewContent} controls className="preview-video" />;
        if (file.type === 'application/pdf') return <embed src={previewContent} type="application/pdf" className="preview-embed" />;

        // HTML-based Previews (Word, Excel, CSV, Markdown)
        const isHtmlPreview =
            file.type.includes('spreadsheetml') || fileExtension === 'xlsx' ||
            file.type.includes('wordprocessingml') || fileExtension === 'docx' ||
            fileExtension === 'csv' ||
            fileExtension === 'md';

        if (isHtmlPreview) {
            const styledHtml = `
                <style>
                    body { color: #ccc; font-family: sans-serif; }
                    table { width: 100%; border-collapse: collapse; }
                    th, td { border: 1px solid #555; padding: 8px; text-align: left; }
                    th { background-color: #444; font-weight: bold; }
                    h1, h2, h3 { border-bottom: 1px solid #555; padding-bottom: 5px; }
                    p, li { line-height: 1.6; }
                    code { background-color: #222; padding: 2px 4px; border-radius: 3px; }
                    pre { background-color: #222; padding: 10px; border-radius: 5px; white-space: pre-wrap; }
                </style>
                ${previewContent}
            `;
            return <div className="html-preview-container" dangerouslySetInnerHTML={{ __html: styledHtml }} />;
        }

        // Code and Text Previews
        if (language && language !== 'markdown') { // Markdown is already handled as HTML
            return (
                <SyntaxHighlighter language={language} style={vscDarkPlus} customStyle={{ margin: 0, height: '100%', background: 'transparent' }} showLineNumbers wrapLines lineProps={{ style: { wordBreak: 'break-all', whiteSpace: 'pre-wrap' } }}>
                    {previewContent}
                </SyntaxHighlighter>
            );
        }

        return <pre>{previewContent}</pre>;
    };

    if (!file) return null;

    return (
        <div className="file-preview-modal-backdrop" onClick={onClose}>
            <div className="file-preview-modal-content" onClick={e => e.stopPropagation()}>
                <div className="file-preview-modal-header">
                    <h3>{file.name}</h3>
                    <button onClick={onClose} className="file-preview-modal-close-btn" title="Close">&times;</button>
                </div>
                <div className="file-preview-modal-body">
                    {renderPreview()}
                </div>
            </div>
        </div>
    );
};