import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import documentService, { BackendDocument } from '../services/documentService';
import LanguageSelector from '../components/LanguageSelector';

const DocumentProcessing: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [doc, setDoc] = useState<BackendDocument | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showLangModal, setShowLangModal] = useState(false);

  useEffect(() => {
    const fetchData = async () => {
      if (!id) return;
      setLoading(true);
      setError(null);
      try {
        const detail = await documentService.detail(Number(id));
        setDoc(detail);
        // Show language selector if document is processed but not translated
        if (detail.status === 'processed' && detail.languages && detail.languages.length > 0 && !detail.translated_text) {
          setShowLangModal(true);
        }
      } catch (e) {
        setError((e as Error).message);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [id]);

  const handleLanguageSelect = async (langCode: string) => {
    if (!id || !doc) return;
    
    try {
      setLoading(true);
      localStorage.setItem('desired_lang', langCode);
      const translated = await documentService.translate(Number(id), langCode);
      setDoc(translated);
      setShowLangModal(false);
    } catch (e) {
      setError((e as Error).message || 'Translation failed');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-[200px] flex items-center justify-center">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  if (error) {
    return <div className="text-red-600">{error}</div>;
  }

  if (!doc) {
    return <div className="text-gray-600">Document not found.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{doc.name}</h1>
          <p className="text-gray-600">Status: <span className="capitalize">{doc.status}</span></p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">Extracted Text</h2>
          <div className="prose max-w-none whitespace-pre-wrap text-sm text-gray-800 min-h-[200px]">
            {doc.text_content || 'No OCR text available yet.'}
          </div>
        </div>
        <div className="card">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">Detected Languages</h2>
          <div className="space-y-2">
            {(doc.languages && doc.languages.length > 0) ? (
              doc.languages.map((l: any, idx: number) => (
                <div key={idx} className="flex items-center justify-between p-2 bg-gray-50 rounded-lg">
                  <span className="text-sm font-medium text-gray-900">
                    {typeof l === 'string' ? l.toUpperCase() : (l.code || 'unknown').toUpperCase()}
                  </span>
                  {typeof l === 'object' && l.confidence && (
                    <span className="text-xs text-gray-600">
                      {Math.round(l.confidence * 100)}%
                    </span>
                  )}
                </div>
              ))
            ) : (
              <p className="text-sm text-gray-500">No languages detected yet.</p>
            )}
          </div>
          {doc.status === 'processed' && doc.languages && doc.languages.length > 0 && !doc.translated_text && (
            <button
              onClick={() => setShowLangModal(true)}
              className="mt-4 w-full btn-primary"
            >
              Select Language for Translation
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">Translated Text</h2>
          <div className="prose max-w-none whitespace-pre-wrap text-sm text-gray-800 min-h-[150px]">
            {doc.translated_text || 'Translation not available. Select a target language above to translate.'}
          </div>
        </div>
        <div className="card">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">Summary</h2>
          <div className="prose max-w-none whitespace-pre-wrap text-sm text-gray-800 min-h-[150px]">
            {doc.summary || 'Summary will be generated after translation.'}
          </div>
        </div>
      </div>

      <LanguageSelector
        isOpen={showLangModal}
        onClose={() => setShowLangModal(false)}
        onSelect={handleLanguageSelect}
        currentLang={localStorage.getItem('desired_lang') || 'en'}
      />
    </div>
  );
};

export default DocumentProcessing;
